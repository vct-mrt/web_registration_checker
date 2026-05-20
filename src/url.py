import requests
from src import log
from src import var
from src import time as app_time
from src import discord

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
        raise FileNotFoundError(f"Tracker file '{file_path}' not found. Please create it with URLs to monitor (one per line).")
    if not urls:
        raise ValueError(f"No URLs found in '{file_path}'. Add at least one URL (one per line).")
    return urls


def add_url(file_path, new_url):
    """Add a URL to the tracker file if not already present. Returns (success, message)."""
    urls = load_urls(file_path)
    if new_url in urls:
        return False, f"{new_url} is already in the list."
    with open(file_path, 'a') as f:
        f.write(f"\n{new_url}")
    return True, f"{new_url} added."


def remove_url(file_path, target_url):
    """Remove a URL from the tracker file. Returns (success, message)."""
    urls = load_urls(file_path)
    if target_url not in urls:
        return False, f"{target_url} not found in the list."
    with open(file_path, 'r') as f:
        lines = f.readlines()
    with open(file_path, 'w') as f:
        for line in lines:
            if line.strip() != target_url:
                f.write(line)
    return True, f"{target_url} removed."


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
            discord.send_discord_alert(url)


def log_result(result, formatted_time):
    """Write a result to the log file."""
    try:
        with open(var.LOG_FILE, 'a') as f:
            f.write(f"{formatted_time} - {result}\n")
    except Exception as e:
        print(f"Error writing to log file: {str(e)}")
