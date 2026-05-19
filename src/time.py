from datetime import datetime
from src import var

def get_current_time():
    """Get the current time in Eastern timezone."""
    return datetime.now(var.TIMEZONE)
