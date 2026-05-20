# Discord Webhook Integration Plan

**Goal**: Add Discord webhook notifications when tracker registrations open. Keep existing desktop alerts as fallback; Discord becomes the primary notification channel.

## Step 1 — Add Discord configuration constants

Add `DISCORD_WEBHOOK_URL` to `src/var.py`, loaded from environment variable `DISCORD_WEBHOOK_URL`. Add `DISCORD_ENABLED` flag (True when env var is set, False otherwise). Add `DISCORD_USERNAME` and `DISCORD_AVATAR_URL` optional config for webhook appearance.

## Step 2 — Implement Discord notification module

Create `src/discord.py` with:
- `send_discord_alert(url: str) -> bool`: POST embed to Discord webhook with registration-open message, tracker URL, and timestamp. Return True on success, False on failure. Use `requests` (already a dependency). Include error handling with logging on failure. Format as Discord embed with color, title, description, and timestamp fields.

## Step 3 — Integrate Discord alerts into check flow

Modify `src/url.py` `check_registration()` to call `send_discord_alert()` alongside existing `show_message_box()` when registrations are open. Discord alert should be non-blocking (threaded like existing alerts). If Discord fails, log warning but don't crash — desktop alert still fires.

## Step 4 — Add discord dependency and update requirements

Add `requests` is already present. No new dependencies needed since Discord webhooks use plain HTTP POST. Update `requirements.txt` if any new dependency is needed.

## Step 5 — Add tests for Discord notification

Write unit tests for `src/discord.py`:
- Test successful webhook POST (mock requests)
- Test failed webhook POST (non-200 response)
- Test disabled webhook (no URL configured)
- Test embed format correctness

## Step 6 — Update documentation

Update CLAUDE.md to reflect new Discord webhook feature, new module, new environment variable, and updated architecture diagram.
