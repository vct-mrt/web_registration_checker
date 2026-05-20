# Web Registration Checker

**Language:** Python 3  
**Primary Purpose:** Monitor private torrent tracker websites for open registration periods and alert user when registrations become available.

## Project Overview

Web Registration Checker is a background scheduler application that periodically checks specified tracker URLs for registration status. When registrations open, it logs the event and sends a Discord webhook notification.

**Key Features:**
- Periodic URL monitoring (configurable interval, default 8 hours)
- Registration status detection based on content indicators
- Discord webhook notifications (rich embeds)
- Logging to `scrape.log`
- Supports multiple URLs via `trackers.txt`
- Environment-based configuration via `.env` file

## Architecture

```
main.py                          Entry point, delegates to process.process()
├── src/
│   ├── process.py              Main scheduler, argument parsing
│   ├── url.py                  HTTP requests & status detection
│   ├── discord.py              Discord webhook notifications
│   ├── log.py                  Log file management
│   ├── time.py                 Timezone utilities
│   └── var.py                  Non-critical global constants (loads .env)
├── .env                        Secrets & sensitive config (gitignored)
├── .env.example                Template for .env
├── trackers.txt                URLs to monitor (REQUIRED, one per line, # for comments)
└── requirements.txt            Dependencies
```

## Module Descriptions

### main.py
Simple entry point that imports and calls `src.process.process()`.

### src/process.py
- `parse_arguments()`: Parses CLI args (default: `-f trackers.txt`)
- `process()`: Orchestrates the application lifecycle
  - Initializes logging
  - Loads URLs from file
  - Runs initial check immediately
  - Schedules periodic checks every `CHECK_INTERVAL_HOURS`
  - Runs event loop until interrupted

Uses the `schedule` library for periodic job execution.

### src/url.py
**Core business logic for registration checking.**
- `load_urls(file_path)`: Reads URLs from file, skips blank lines and comments (`#`)
  - Raises `FileNotFoundError` if file not found (no default fallback)
  - Raises `ValueError` if file contains no valid URLs
- `check_single_url(url, closed_indicators)`: HTTP GET request + content inspection
  - Returns `(status_message, is_open)` tuple
  - Detects closed registrations by searching for indicators in response text
- `check_registration(urls)`: Main check routine
  - Gets formatted timestamp (Eastern timezone)
  - Checks each URL sequentially
  - Prints results to console
  - Logs results to file
  - Calls `discord.send_discord_alert()` for open registrations

### src/discord.py
- `send_discord_alert(url: str) -> bool`: POSTs a rich embed to Discord webhook
  - Green embed with title, tracker URL, UTC timestamp
  - Returns True on success, False on failure
  - Skips silently if webhook URL not configured
  - Includes optional username and avatar from config

### src/log.py
- `initialize_log_file()`: Creates `scrape.log` if missing

### src/time.py
- `get_current_time()`: Returns `datetime.now()` in Eastern timezone (`US/Eastern`)

### src/var.py
Non-critical global constants. Loads `.env` via `python-dotenv` on import.
- `LOG_FILE`: Path to log file (`scrape.log` in home directory)
- `CHECK_INTERVAL_HOURS`: Interval between checks (default: 8)
- `TIMEZONE`: Eastern timezone object
- `TIME_FORMAT`: Timestamp format (`"%m-%d-%Y %H:%M:%S"`)
- `CLOSED_INDICATORS`: List of strings that indicate closed registrations
- `DISCORD_WEBHOOK_URL`: From `.env` — Discord webhook endpoint
- `DISCORD_USERNAME`: From `.env` — bot display name (default: `Registration Checker`)
- `DISCORD_AVATAR_URL`: From `.env` — optional bot avatar URL

## Data Files

### trackers.txt
Plain text file with one URL per line. Example:
```
https://drunkenslug.com/register
https://torr9.net/
# Comment lines are ignored
```

Supports inline comments and blank lines (both ignored).

### scrape.log
Auto-generated log file. Format:
```
MM-DD-YYYY HH:MM:SS - [URL] - [Status]
```

## Dependencies

- `requests`: HTTP requests (also used for Discord webhooks)
- `python-dotenv`: Loads `.env` file into environment
- `pytz`: Timezone handling
- `schedule`: Job scheduling library

## Running the Application

**Basic usage:**
```bash
python main.py
```

**Custom tracker file:**
```bash
python main.py -f /path/to/urls.txt
```

The application:
1. Runs an immediate check
2. Enters infinite scheduler loop
3. Checks URLs every 8 hours
4. Exits on `Ctrl+C`

## Key Behaviors

- Runs checks **sequentially** (one URL at a time)
- Discord alerts sent synchronously per URL (webhook POST is fast)
- Log file appends (never truncates)
- Empty/comment lines in trackers.txt are **silently ignored**
- URLs are checked **as-is** (no URL validation)
- Registration status determined by **exact string matching** against `CLOSED_INDICATORS`
- If registrations aren't explicitly closed, they're assumed **open**

## Configuration

**Sensitive config** (`.env` file — see `.env.example`):
- `DISCORD_WEBHOOK_URL` → Discord channel webhook endpoint
- `DISCORD_USERNAME` → bot display name
- `DISCORD_AVATAR_URL` → bot avatar

**Non-critical globals** (`src/var.py`):
- `CHECK_INTERVAL_HOURS` → change check frequency
- `TIMEZONE` → change timezone for timestamps
- `CLOSED_INDICATORS` → add/remove patterns that indicate closed registration

Change tracker URLs by editing `trackers.txt` (one URL per line).

## Potential Issues & Considerations

1. **No request timeout**: `requests.get()` calls lack timeout parameter; can hang indefinitely
2. **Broad "open" detection**: Assumes registrations are open unless a closed indicator is found; could trigger false positives
3. **No SSL verification options**: Could fail on sites with cert issues
4. **Duplicate notifications**: No deduplication; same URL checked twice = two alerts
5. **Blocking I/O**: Sequential URL checking; slow URLs delay entire batch
6. **No rate limiting**: No delays between requests to trackers
7. **Discord webhook failure**: If webhook POST fails, only logged to console — no retry

## Current Branch

Branch: `discordWebHook` (working on Discord webhook integration feature)
