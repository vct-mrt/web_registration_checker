from datetime import datetime, timezone

import requests

from src import var


def send_discord_alert(url: str) -> bool:
    """
    Send a Discord webhook notification when a tracker registration opens.

    Returns True on HTTP 2xx response, False otherwise.
    If DISCORD_WEBHOOK_URL is not configured, returns False silently.
    """
    webhook_url = var.DISCORD_WEBHOOK_URL
    if not webhook_url:
        return False

    payload: dict = {
        "embeds": [
            {
                "title": "Registration Open!",
                "description": f"Registrations for {url} are open!",
                "color": 0x00FF00,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        ]
    }

    if var.DISCORD_USERNAME:
        payload["username"] = var.DISCORD_USERNAME

    if var.DISCORD_AVATAR_URL:
        payload["avatar_url"] = var.DISCORD_AVATAR_URL

    try:
        response = requests.post(webhook_url, json=payload)
        if response.ok:
            return True
        print(
            f"Discord webhook failed for {url}: "
            f"HTTP {response.status_code} - {response.text}"
        )
        return False
    except Exception as e:
        print(f"Discord webhook error for {url}: {str(e)}")
        return False
