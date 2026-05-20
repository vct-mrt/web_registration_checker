from src import var

def initialize_log_file():
    """Create the log file if it doesn't exist."""
    try:
        open(var.LOG_FILE, 'a').close()
    except Exception as e:
        print(f"An error occurred while creating the file {var.LOG_FILE}: {str(e)}")
