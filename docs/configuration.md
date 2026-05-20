# Configuration

## Environment Variables (`.env`)

Copy `.env.example` to `.env` and fill in values:

```bash
cp .env.example .env
```

| Variable | Required | Default | Description |
|---|---|---|---|
| `DISCORD_WEBHOOK_URL` | No | — | Discord channel webhook URL. If empty, no notifications sent. |
| `DISCORD_USERNAME` | No | `Registration Checker` | Bot display name in Discord. |
| `DISCORD_AVATAR_URL` | No | — | Bot avatar image URL. |

### Getting a Discord Webhook URL

1. Open Discord, go to the target channel
2. **Edit Channel** > **Integrations** > **Webhooks**
3. Click **New Webhook**, copy the URL
4. Paste in `.env` as `DISCORD_WEBHOOK_URL`

## Tracker URLs (`trackers.txt`)

One URL per line. Lines starting with `#` are comments. Blank lines are ignored.

```txt
https://drunkenslug.com/register
https://torr9.net/
# This line is a comment
```

## Application Constants (`src/var.py`)

These can be edited directly in code:

| Constant | Default | Description |
|---|---|---|
| `CHECK_INTERVAL_HOURS` | `8` | Hours between each check cycle |
| `TIMEZONE` | `US/Eastern` | Timezone for log timestamps |
| `TIME_FORMAT` | `%m-%d-%Y %H:%M:%S` | Timestamp format |
| `CLOSED_INDICATORS` | *(see below)* | Strings that indicate closed registration |

### Closed Indicators

To add detection for a new tracker, add the "registration closed" text from its page to the `CLOSED_INDICATORS` list in `src/var.py`:

```python
CLOSED_INDICATORS = [
    "Sorry! The Bar is closed",
    "Sorry, registrations are closed",
    "Registrations are currently invite only",
    "Your new indicator here"
]
```
