import os
from pytz import timezone

LOG_FILE = os.path.expanduser('scrape.log')
CHECK_INTERVAL_HOURS = 8
TIMEZONE = timezone('US/Eastern')
TIME_FORMAT = "%m-%d-%Y %H:%M:%S"
CLOSED_INDICATORS = [
    "Sorry! The Bar is closed",
    "Sorry, registrations are closed",
    "Registrations are currently invite only"
]