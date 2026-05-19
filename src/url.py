import requests
import threading
from src import log
from src import var
from src import time as app_time

def load_urls(file_path):
    """
    Load URLs from a file (one per line).
    Ignores empty lines and comments (lines starting with #).
    """
    urls = []
    try:
        with open(file_path, 'r') as f:
            for line in f:
                url = line.strip()
                # Ignore empty lines and comments
                if url and not url.startswith('#'):
                    urls.append(url)
    except FileNotFoundError:
        print(f"Warning: File '{file_path}' not found. Using default URLs.")
        urls = [
            'https://drunkenslug.com/register',
            'https://example.com/register1',
            'https://example.com/register2'
        ]
    return urls

def check_single_url(url, closed_indicators):
    """
    Check if a single URL's registration is open or closed.
    Returns a tuple: (status_message, is_open)
    """
    try:
        response = requests.get(url)
        if response.status_code == 200:
            # Check if any closed indicator is in the response
            is_closed = any(indicator in response.text for indicator in closed_indicators)

            if is_closed:
                status = f"{url} - Closed"
                return status, False
            else:
                status = f"{url} - Registrations are open!"
                return status, True
        else:
            status = f"{url} - Failed to retrieve website content. Status code: {response.status_code}"
            return status, False
    except Exception as e:
        status = f"{url} - An error occurred: {str(e)}"
        return status, False

def check_registration(urls):
    """Check registration status for all URLs and log/alert results."""
    lt = app_time.get_current_time()
    formatted_time = lt.strftime(var.TIME_FORMAT)

    print(f"checking... Time is:{formatted_time}\n")

    for url in urls:
        status, is_open = check_single_url(url, var.CLOSED_INDICATORS)

        # Print result
        print(f"{formatted_time} - {status}\n")

        # Log result
        log_result(status, formatted_time)

        # Show alert if registrations are open
        if is_open:
            threading.Thread(target=log.show_message_box, args=(url,)).start()


def log_result(result, formatted_time):
    """Write a result to the log file."""
    try:
        with open(var.LOG_FILE, 'a') as f:
            f.write(f"{formatted_time} - {result}\n")
    except Exception as e:
        print(f"Error writing to log file: {str(e)}")
