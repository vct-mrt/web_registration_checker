import pymsgbox
from src import var

def initialize_log_file():
    """Create the log file if it doesn't exist."""
    try:
        open(var.LOG_FILE, 'a').close()
    except Exception as e:
        print(f"An error occurred while creating the file {var.LOG_FILE}: {str(e)}")

def show_message_box(url):
    """Display a pop-up alert when registrations are open."""
    pymsgbox.alert(f'Registrations for {url} are open!', 'Registration Alert')
