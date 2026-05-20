import requests
from urllib.parse import urlparse, urljoin
from src import var
from src import time as app_time
from src import discord

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9,fr;q=0.8",
}
REQUEST_TIMEOUT = 15
MIN_CONTENT_LENGTH = 200

REGISTRATION_PATHS = ["/register", "/signup", "/account/register"]

BUILTIN_CLOSED_PATTERNS = [
    "registrationmode\":\"closed",
    "registrationmode\\\":\\\"closed",
    "\"registration_open\":false",
    "\"registration_open\": false",
]

CLOUDFLARE_PATTERNS = [
    "just a moment",
    "challenges.cloudflare.com",
    "cf-chl-bypass",
]

OPEN_KEYWORDS = [
    "register", "registration", "signup", "sign up", "sign-up",
    "inscription", "s'inscrire", "s&#x27;inscrire",
    "create account", "créer un compte", "create_account",
    "rejoindre", "join",
]


def load_urls(file_path):
    """Load URLs from a file (one per line). Ignores empty lines and comments."""
    urls = []
    try:
        with open(file_path, 'r') as f:
            for line in f:
                u = line.strip()
                if u and not u.startswith('#'):
                    urls.append(u)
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


def _get_registration_url(base_url):
    """Derive registration page URL from a base URL."""
    parsed = urlparse(base_url)
    path = parsed.path.rstrip("/")
    for reg_path in REGISTRATION_PATHS:
        if path.endswith(reg_path):
            return None
    return urljoin(base_url.rstrip("/") + "/", "register")


def _fetch_page(target_url):
    """Fetch a URL. Returns (response, error_message)."""
    try:
        response = requests.get(target_url, headers=HEADERS, timeout=REQUEST_TIMEOUT)
        return response, None
    except requests.Timeout:
        return None, "Request timed out"
    except requests.ConnectionError:
        return None, "Connection failed"
    except Exception as e:
        return None, str(e)


def _is_cloudflare_challenge(text_lower):
    return sum(1 for p in CLOUDFLARE_PATTERNS if p in text_lower) >= 2


def _has_closed_indicators(text_lower, closed_indicators):
    for indicator in closed_indicators:
        if indicator.lower() in text_lower:
            return True
    for pattern in BUILTIN_CLOSED_PATTERNS:
        if pattern in text_lower:
            return True
    return False


def _has_open_content(text_lower):
    return any(kw in text_lower for kw in OPEN_KEYWORDS)


def _analyze_page(text, closed_indicators):
    """
    Analyze page content for registration status.
    Returns: "closed", "open", "cloudflare", "empty", or "unknown".
    """
    if len(text.strip()) < MIN_CONTENT_LENGTH:
        return "empty"

    text_lower = text.lower()

    if _is_cloudflare_challenge(text_lower):
        return "cloudflare"

    if _has_closed_indicators(text_lower, closed_indicators):
        return "closed"

    if _has_open_content(text_lower):
        return "open"

    return "unknown"


STATUS_MESSAGES = {
    "closed": "{url} - Closed",
    "open": "{url} - Registrations are open!",
    "cloudflare": "{url} - Cloudflare protection, cannot check",
    "empty": "{url} - Empty response, cannot determine status",
    "unknown": "{url} - No registration content detected",
    "error": "{url} - Error: {detail}",
    "http_error": "{url} - HTTP {detail}",
}


def check_single_url(url, closed_indicators):
    """
    Check if a URL's registration is open or closed.
    Returns (status_message, is_open).

    Strategy:
    - Try /register page first (most trackers put status there)
    - Fall back to original URL
    - Closed indicators → definitely closed
    - No closed + has registration content → open
    - Empty / Cloudflare / no content → unknown (never alert)
    """
    reg_url = _get_registration_url(url)

    # Try registration page first
    if reg_url:
        response, error = _fetch_page(reg_url)
        if not error and response.status_code == 200:
            result = _analyze_page(response.text, closed_indicators)
            if result != "unknown" and result != "empty":
                is_open = result == "open"
                msg = STATUS_MESSAGES[result].format(url=url, detail="")
                return msg, is_open

    # Fall back to original URL
    response, error = _fetch_page(url)
    if error:
        return STATUS_MESSAGES["error"].format(url=url, detail=error), False

    if response.status_code != 200:
        return STATUS_MESSAGES["http_error"].format(url=url, detail=response.status_code), False

    result = _analyze_page(response.text, closed_indicators)
    is_open = result == "open"
    msg = STATUS_MESSAGES[result].format(url=url, detail="")
    return msg, is_open


def check_registration(urls):
    """Check registration status for all URLs and log/alert results."""
    lt = app_time.get_current_time()
    formatted_time = lt.strftime(var.TIME_FORMAT)

    print(f"checking... Time is:{formatted_time}\n")

    for u in urls:
        status, is_open = check_single_url(u, var.CLOSED_INDICATORS)

        print(f"{formatted_time} - {status}\n")

        log_result(status, formatted_time)

        if is_open:
            discord.send_discord_alert(u)


def log_result(result, formatted_time):
    """Write a result to the log file."""
    try:
        with open(var.LOG_FILE, 'a') as f:
            f.write(f"{formatted_time} - {result}\n")
    except Exception as e:
        print(f"Error writing to log file: {str(e)}")
