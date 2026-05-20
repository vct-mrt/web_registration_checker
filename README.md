# Web Registration Checker

Monitor private torrent tracker websites for open registration periods. When registrations open, get notified via Discord webhook.

## Features

- Periodic URL monitoring (default: every 8 hours)
- Registration status detection via content analysis
- Discord webhook notifications with rich embeds
- Logging to `scrape.log`
- Multiple URLs via `trackers.txt`

## Quick Start

### Prerequisites

- Python 3.6+

### Installation

```bash
git clone <repo-url>
cd web_registration_checker
pip install -r requirements.txt
```

### Setup

1. **Configure tracker URLs** — edit `trackers.txt` (one URL per line):
   ```
   https://drunkenslug.com/register
   https://torr9.net/
   ```

2. **Configure Discord notifications** (optional) — copy and fill `.env`:
   ```bash
   cp .env.example .env
   ```
   Set `DISCORD_WEBHOOK_URL` to your Discord channel webhook URL.
   See [Configuration](docs/configuration.md) for details.

### Run

```bash
python main.py
```

With a custom tracker file:
```bash
python main.py -f /path/to/urls.txt
```

The app runs an immediate check, then repeats every 8 hours. Stop with `Ctrl+C`.

## How It Works

The checker fetches each tracker URL and searches the page content for known "registration closed" indicators. If none are found, registration is assumed **open** and a Discord alert is sent.

See [Architecture](docs/architecture.md) for full module breakdown and flow.

## Documentation

- [Architecture](docs/architecture.md) — project structure, modules, detection logic
- [Configuration](docs/configuration.md) — environment variables, tracker URLs, constants

## Dependencies

| Package | Purpose |
|---|---|
| `requests` | HTTP requests |
| `python-dotenv` | `.env` file loading |
| `pytz` | Timezone handling |
| `schedule` | Job scheduling |
