import os
from dotenv import load_dotenv
from pytz import timezone

load_dotenv()

LOG_FILE = os.path.expanduser('scrape.log')
CHECK_INTERVAL_HOURS = 8
TIMEZONE = timezone('US/Eastern')
TIME_FORMAT = "%m-%d-%Y %H:%M:%S"
CLOSED_INDICATORS = [
    "Sorry! The Bar is closed",
    "Sorry, registrations are closed",
    "Registrations are currently invite only"
]

DISCORD_WEBHOOK_URL = os.environ.get('DISCORD_WEBHOOK_URL')
DISCORD_USERNAME = os.environ.get('DISCORD_USERNAME', 'Registration Checker')
DISCORD_AVATAR_URL = os.environ.get('DISCORD_AVATAR_URL')