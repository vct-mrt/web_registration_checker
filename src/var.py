import os
from dotenv import load_dotenv, dotenv_values
from pytz import timezone

load_dotenv()

_config = dotenv_values(".config")

LOG_FILE = os.path.expanduser(_config.get("LOG_FILE", "scrape.log"))
CHECK_INTERVAL_HOURS = int(_config.get("CHECK_INTERVAL_HOURS", "8"))
TIMEZONE = timezone(_config.get("TIMEZONE", "US/Eastern"))
TIME_FORMAT = _config.get("TIME_FORMAT", "%m-%d-%Y %H:%M:%S")
TRACKERS_FILE = _config.get("TRACKERS_FILE", "trackers.txt")
CLOSED_INDICATORS = [
    s.strip() for s in _config.get(
        "CLOSED_INDICATORS",
        "Sorry! The Bar is closed,Sorry registrations are closed,Registrations are currently invite only,Inscriptions fermées,inscriptions sont fermées,inscription fermée,sur invitation uniquement,par invitation uniquement,currently closed,not accepting registrations,registration disabled,signups are closed,invite only"
    ).split(",")
]

DISCORD_WEBHOOK_URL = os.environ.get('DISCORD_WEBHOOK_URL')
DISCORD_USERNAME = _config.get("DISCORD_USERNAME", "Registration Checker")
DISCORD_AVATAR_URL = _config.get("DISCORD_AVATAR_URL") or os.environ.get('DISCORD_AVATAR_URL')
DISCORD_BOT_TOKEN = os.environ.get('DISCORD_BOT_TOKEN')
DISCORD_CHANNEL_ID = os.environ.get('DISCORD_CHANNEL_ID')
