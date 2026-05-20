# Architecture

## Project Structure

```
web_registration_checker/
├── main.py                  Entry point
├── src/
│   ├── process.py           Scheduler & CLI argument parsing
│   ├── url.py               HTTP requests & registration detection
│   ├── discord.py           Discord webhook notifications
│   ├── log.py               Log file management
│   ├── time.py              Timezone utilities
│   └── var.py               Global constants & env config
├── trackers.txt             URLs to monitor (one per line)
├── .env                     Secrets (gitignored)
├── .env.example             Template for .env
├── requirements.txt         Python dependencies
└── scrape.log               Auto-generated log file
```

## Flow

```
main.py
  └─> process.process()
        ├─> log.initialize_log_file()      Create scrape.log if missing
        ├─> url.load_urls(file)            Read tracker URLs from file
        ├─> url.check_registration(urls)   Immediate first check
        └─> schedule loop (every N hours)
              └─> url.check_registration(urls)
                    ├─> url.check_single_url()   HTTP GET + content inspection
                    ├─> log_result()             Append to scrape.log
                    └─> discord.send_discord_alert()  if registration open
```

## Module Details

### main.py
Entry point. Calls `src.process.process()` and exits with return code.

### src/process.py
- `parse_arguments()` — CLI args, default `-f trackers.txt`
- `process()` — initializes logging, loads URLs, runs first check, enters scheduler loop (`schedule` library), exits on `Ctrl+C`

### src/url.py
Core business logic.
- `load_urls(file_path)` — reads URLs from file, skips blanks and `#` comments, falls back to hardcoded defaults if file missing
- `check_single_url(url, closed_indicators)` — HTTP GET, searches response text for closed indicators, returns `(status_message, is_open)` tuple
- `check_registration(urls)` — iterates URLs sequentially, logs results, triggers Discord alert on open registration
- `log_result(result, formatted_time)` — appends to `scrape.log`

### src/discord.py
- `send_discord_alert(url)` — POST rich embed to Discord webhook (green color, tracker URL, UTC timestamp). Skips silently if webhook URL not set.

### src/log.py
- `initialize_log_file()` — creates `scrape.log` if it doesn't exist

### src/time.py
- `get_current_time()` — returns `datetime.now()` in Eastern timezone

### src/var.py
Loads `.env` on import via `python-dotenv`. Exposes:
- `LOG_FILE` — path to `scrape.log`
- `CHECK_INTERVAL_HOURS` — interval between checks (default: 8)
- `TIMEZONE` — Eastern timezone
- `TIME_FORMAT` — timestamp format
- `CLOSED_INDICATORS` — list of strings indicating closed registration
- `DISCORD_WEBHOOK_URL`, `DISCORD_USERNAME`, `DISCORD_AVATAR_URL` — from `.env`

## Detection Logic

Registration status is determined by **negative matching**: if any string from `CLOSED_INDICATORS` is found in the page HTML, registration is considered closed. Otherwise, it's assumed open.

Current indicators:
- `"Sorry! The Bar is closed"`
- `"Sorry, registrations are closed"`
- `"Registrations are currently invite only"`
