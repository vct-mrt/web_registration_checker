# Web Registration Checker

**Language:** Python 3
**Primary Purpose:** Monitor private torrent tracker websites for open registration periods and alert user when registrations become available.

## Project Overview

Web Registration Checker is a Discord bot that periodically checks specified tracker URLs for registration status. When registrations open, it logs the event and sends Discord notifications. Users can interact with the bot via commands to trigger checks, add/remove URLs.

**Key Features:**
- Periodic URL monitoring (configurable interval, default 8 hours)
- Registration status detection based on content indicators
- Discord bot with slash commands (`/refresh`, `/add`, `/remove`, `/list`, `/config`, `/setconfig`, `/interval`, `/timezone`, `/indicators`, `/addind`, `/removeind`, `/restart`)
- Discord webhook notifications for open registrations (rich embeds)
- Logging to `scrape.log`
- Supports multiple URLs via `trackers.txt` (required)
- Configuration split: `.config` for settings, `.env` for secrets

## Architecture

```
main.py                          Entry point, delegates to process.process()
├── src/
│   ├── process.py              Bot startup, argument parsing
│   ├── bot.py                  Discord bot (commands + background scheduler)
│   ├── url.py                  HTTP requests, status detection, URL management
│   ├── discord.py              Discord webhook notifications
│   ├── log.py                  Log file management
│   ├── time.py                 Timezone utilities
│   └── var.py                  Config loader (reads .config + .env)
├── .config                     Non-secret settings (interval, timezone, indicators...)
├── .config.example             Template for .config
├── .env                        Secrets (bot token, webhook URL, channel ID)
├── .env.example                Template for .env
├── trackers.txt                URLs to monitor (REQUIRED, one per line, # for comments)
└── requirements.txt            Dependencies
```

## Module Descriptions

### main.py
Simple entry point that imports and calls `src.process.process()`.

### src/process.py
- `parse_arguments()`: Parses CLI args (default: `-f trackers.txt`)
- `process()`: Initializes logging, checks for bot token, starts Discord bot

### src/bot.py
**Discord bot with slash commands and background scheduler.**
- `run_bot(file_path)`: Entry point — loads URLs, starts bot
- Uses `app_commands` (slash commands via `bot.tree.command()`), synced on first `on_ready`
- Slash commands:
  - `/refresh` — reload URLs from file + run check (uses `defer()` for long operations)
  - `/add <new_url>` — add URL to `trackers.txt`
  - `/remove <target_url>` — remove URL from `trackers.txt`
  - `/list` — show all monitored URLs
  - `/config` — display all current config values
  - `/setconfig <key> <value>` — change any `.config` key at runtime
  - `/interval <hours>` — shortcut to change check interval + restart scheduler
  - `/timezone <tz>` — change timezone (validates via pytz)
  - `/indicators` — show closed registration indicators
  - `/addind <text>` — add a closed indicator
  - `/removeind <text>` — remove a closed indicator
  - `/restart` — restart the bot process (`os.execv`)
- No custom help command — Discord shows slash command descriptions natively
- Config changes via commands persist to `.config` and reload `var` module via `importlib.reload()`
- Background task: `scheduled_check` runs `check_registration()` every `CHECK_INTERVAL_HOURS`
- URLs and file_path stored as `bot.urls` and `bot.file_path`

### src/url.py
**Core business logic for registration checking.**
- `load_urls(file_path)`: Reads URLs from file, skips blank lines and comments (`#`)
  - Raises `FileNotFoundError` if file not found (no default fallback)
  - Raises `ValueError` if file contains no valid URLs
- `add_url(file_path, new_url)`: Appends URL to tracker file. Returns `(success, message)`
- `remove_url(file_path, target_url)`: Removes URL from tracker file. Returns `(success, message)`
- `check_single_url(url, closed_indicators)`: Multi-step registration detection
  - Returns `(status_message, is_open)` tuple
  - Tries `/register` page first (derived from base URL), falls back to original URL
  - Uses proper User-Agent header + 15s timeout
  - Detection logic (three-state, conservative — only alerts on confirmed open):
    1. Empty response (< 200 chars) → unknown, no alert
    2. Cloudflare challenge detected → unknown, no alert
    3. Closed indicators found (case-insensitive, includes built-in JSON patterns like `registrationMode":"CLOSED"`) → closed, no alert
    4. Registration-related keywords found + no closed indicators → **open, alert sent**
    5. No registration content detected → unknown, no alert
- `check_registration(urls)`: Main check routine
  - Gets formatted timestamp (configurable timezone)
  - Checks each URL sequentially
  - Prints results to console, logs to file
  - Calls `discord.send_discord_alert()` only for confirmed open registrations
- Helper functions: `_get_registration_url()`, `_fetch_page()`, `_analyze_page()`, `_is_cloudflare_challenge()`, `_has_closed_indicators()`, `_has_open_content()`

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
Loads config from `.config` (via `dotenv_values`) and secrets from `.env` (via `load_dotenv`).
All values have hardcoded defaults as fallback.
- `LOG_FILE`: Path to log file (default: `scrape.log`)
- `CHECK_INTERVAL_HOURS`: Interval between checks (default: 8)
- `TIMEZONE`: Timezone object (default: `US/Eastern`)
- `TIME_FORMAT`: Timestamp format (default: `"%m-%d-%Y %H:%M:%S"`)
- `TRACKERS_FILE`: Path to tracker URLs file (default: `trackers.txt`)
- `CLOSED_INDICATORS`: List of strings parsed from comma-separated config value
- `DISCORD_WEBHOOK_URL`: From `.env`
- `DISCORD_USERNAME`: From `.config` (default: `Registration Checker`)
- `DISCORD_AVATAR_URL`: From `.config` or `.env`
- `DISCORD_BOT_TOKEN`: From `.env`
- `DISCORD_CHANNEL_ID`: From `.env`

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
- `python-dotenv`: Loads `.env` and `.config` files
- `pytz`: Timezone handling
- `discord.py`: Discord bot framework
- `schedule`: (legacy, kept in requirements.txt)

## Running the Application

**Prerequisites:**
1. Create a Discord bot on Developer Portal
2. Enable **Message Content Intent** (Bot → Privileged Gateway Intents → Message Content Intent)
3. Invite bot to server: `https://discord.com/oauth2/authorize?client_id=APP_ID&scope=bot&permissions=2048`
4. Fill `.env` with `DISCORD_BOT_TOKEN`, `DISCORD_WEBHOOK_URL`, and `DISCORD_CHANNEL_ID`
5. `pip install -r requirements.txt` (use `--break-system-packages` if no venv)

**Basic usage:**
```bash
python main.py
```

**Custom tracker file:**
```bash
python main.py -f /path/to/urls.txt
```

The bot connects to Discord and:
1. Starts listening for commands
2. Runs background checks every `CHECK_INTERVAL_HOURS`
3. Exits on `Ctrl+C`

## Configuration

**Settings** (`.config` file — see `.config.example`):
- `CHECK_INTERVAL_HOURS` → check frequency in hours
- `TIMEZONE` → timezone for timestamps
- `TIME_FORMAT` → timestamp format string
- `LOG_FILE` → log file path
- `TRACKERS_FILE` → tracker URLs file path
- `CLOSED_INDICATORS` → comma-separated patterns indicating closed registration
- `DISCORD_USERNAME` → bot display name
- `DISCORD_AVATAR_URL` → bot avatar URL

**Secrets** (`.env` file — see `.env.example`):
- `DISCORD_BOT_TOKEN` → bot authentication token
- `DISCORD_WEBHOOK_URL` → webhook endpoint for registration alerts
- `DISCORD_CHANNEL_ID` → channel for bot status messages

Change tracker URLs by editing `trackers.txt` or via `/add`/`/remove` bot commands.

## Potential Issues & Considerations

1. **No SSL verification options**: Could fail on sites with cert issues
2. **Duplicate notifications**: No deduplication; same URL checked twice = two alerts
3. **Blocking I/O**: Sequential URL checking; slow URLs delay entire batch
4. **No rate limiting**: No delays between requests to trackers
5. **Discord webhook failure**: If webhook POST fails, only logged to console — no retry
6. **Cloudflare-protected sites**: Cannot check sites behind Cloudflare challenges (returns HTTP 403)
7. **SPA-only sites**: Sites that render registration forms purely via client-side JS may show as "no registration content"

## Current Branch

Branch: `discordWebHook` (Discord bot integration + webhook notifications)
