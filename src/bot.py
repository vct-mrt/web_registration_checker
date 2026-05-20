import discord
from discord import app_commands
from discord.ext import commands, tasks
from src import url
from src import var
import importlib
import os
import sys
from dotenv import dotenv_values

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)


@bot.event
async def on_ready():
    print(f"Bot connected as {bot.user} (ID: {bot.user.id})")
    if not getattr(bot, "synced", False):
        await bot.tree.sync()
        bot.synced = True
        print("Slash commands synced.")
    if not scheduled_check.is_running():
        scheduled_check.start()


@tasks.loop(hours=var.CHECK_INTERVAL_HOURS)
async def scheduled_check():
    channel_id = int(var.DISCORD_CHANNEL_ID) if var.DISCORD_CHANNEL_ID else None
    if channel_id is None:
        print("DISCORD_CHANNEL_ID not set; skipping scheduled check notification.")
        url.check_registration(bot.urls)
        return

    channel = bot.get_channel(channel_id)
    if channel is None:
        print(f"Channel {channel_id} not found; skipping scheduled check notification.")
        url.check_registration(bot.urls)
        return

    url.check_registration(bot.urls)
    embed = discord.Embed(
        title="Scheduled Check Complete",
        description=f"Checked **{len(bot.urls)}** tracker(s). Open registrations (if any) were alerted above.",
        color=discord.Color.blurple(),
    )
    embed.set_footer(text=f"Next check in {var.CHECK_INTERVAL_HOURS}h")
    await channel.send(embed=embed)


@scheduled_check.before_loop
async def before_scheduled_check():
    await bot.wait_until_ready()


CONFIG_PATH = ".config"


def read_config():
    return dotenv_values(CONFIG_PATH)


def write_config(key, value):
    lines = []
    found = False
    with open(CONFIG_PATH, 'r') as f:
        for line in f:
            if line.strip() and not line.strip().startswith('#') and '=' in line:
                k = line.split('=', 1)[0]
                if k == key:
                    lines.append(f"{key}={value}\n")
                    found = True
                    continue
            lines.append(line)
    if not found:
        lines.append(f"{key}={value}\n")
    with open(CONFIG_PATH, 'w') as f:
        f.writelines(lines)
    importlib.reload(var)


@bot.tree.command(name="refresh", description="Reload URLs from file and run an immediate registration check.")
async def refresh(interaction: discord.Interaction):
    await interaction.response.defer()
    try:
        bot.urls = url.load_urls(bot.file_path)
    except (FileNotFoundError, ValueError) as e:
        await interaction.followup.send(f"Failed to reload URLs: {e}")
        return

    await interaction.followup.send(f"Reloaded **{len(bot.urls)}** URL(s). Running check now...")
    url.check_registration(bot.urls)
    await interaction.followup.send(f"Check complete for **{len(bot.urls)}** URL(s). Open registrations (if any) were alerted via webhook.")


@bot.tree.command(name="add", description="Add a tracker URL to the monitoring list.")
@app_commands.describe(new_url="The tracker URL to add.")
async def add(interaction: discord.Interaction, new_url: str):
    try:
        success, message = url.add_url(bot.file_path, new_url)
    except (FileNotFoundError, ValueError) as e:
        await interaction.response.send_message(f"Error accessing tracker file: {e}")
        return

    await interaction.response.send_message(message)

    if success:
        try:
            bot.urls = url.load_urls(bot.file_path)
        except (FileNotFoundError, ValueError) as e:
            await interaction.followup.send(f"URL was added but failed to reload list: {e}")


@bot.tree.command(name="remove", description="Remove a tracker URL from the monitoring list.")
@app_commands.describe(target_url="The tracker URL to remove.")
async def remove(interaction: discord.Interaction, target_url: str):
    try:
        success, message = url.remove_url(bot.file_path, target_url)
    except (FileNotFoundError, ValueError) as e:
        await interaction.response.send_message(f"Error accessing tracker file: {e}")
        return

    await interaction.response.send_message(message)

    if success:
        try:
            bot.urls = url.load_urls(bot.file_path)
        except (FileNotFoundError, ValueError) as e:
            await interaction.followup.send(f"URL was removed but failed to reload list: {e}")


@bot.tree.command(name="list", description="Show all currently monitored URLs.")
async def list_urls(interaction: discord.Interaction):
    if not bot.urls:
        await interaction.response.send_message("No URLs are currently being monitored.")
        return

    embed = discord.Embed(
        title="Monitored Trackers",
        color=discord.Color.blue(),
    )
    embed.description = "\n".join(f"`{u}`" for u in bot.urls)
    embed.set_footer(text=f"{len(bot.urls)} tracker(s) | checks every {var.CHECK_INTERVAL_HOURS}h")
    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="config", description="Display current configuration.")
async def show_config(interaction: discord.Interaction):
    config = read_config()
    embed = discord.Embed(title="Current Configuration", color=discord.Color.blue())
    for key, value in config.items():
        display_value = value if value else "(empty)"
        embed.add_field(name=key, value=f"`{display_value}`", inline=False)
    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="setconfig", description="Set a configuration value.")
@app_commands.describe(key="Config key to change (uppercase).", value="New value to set.")
async def set_config(interaction: discord.Interaction, key: str, value: str):
    config = read_config()
    key = key.upper()
    if key not in config:
        await interaction.response.send_message(f"Unknown config key: `{key}`")
        return
    write_config(key, value)
    await interaction.response.send_message(f"`{key}` set to `{value}`.")
    if key == "CHECK_INTERVAL_HOURS":
        scheduled_check.change_interval(hours=int(value))
        await interaction.followup.send(f"Scheduler updated to every {value} hours.")


@bot.tree.command(name="interval", description="Set the check interval in hours.")
@app_commands.describe(hours="Number of hours between checks (minimum 1).")
async def set_interval(interaction: discord.Interaction, hours: int):
    if hours < 1:
        await interaction.response.send_message("Interval must be at least 1 hour.")
        return
    write_config("CHECK_INTERVAL_HOURS", str(hours))
    scheduled_check.change_interval(hours=hours)
    await interaction.response.send_message(f"Check interval set to {hours} hours.")


@bot.tree.command(name="timezone", description="Set the timezone for timestamps.")
@app_commands.describe(tz="Timezone string (e.g. Europe/Paris, US/Eastern).")
async def set_timezone(interaction: discord.Interaction, tz: str):
    try:
        from pytz import timezone
        timezone(tz)
    except Exception:
        await interaction.response.send_message(f"Invalid timezone: `{tz}`")
        return
    write_config("TIMEZONE", tz)
    await interaction.response.send_message(f"Timezone set to `{tz}`.")


@bot.tree.command(name="indicators", description="Show current closed registration indicators.")
async def show_indicators(interaction: discord.Interaction):
    config = read_config()
    indicators = [s.strip() for s in config.get("CLOSED_INDICATORS", "").split(",")]
    embed = discord.Embed(title="Closed Indicators", color=discord.Color.orange())
    for i, ind in enumerate(indicators, 1):
        embed.add_field(name=f"#{i}", value=f"`{ind}`", inline=False)
    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="addind", description="Add a closed registration indicator.")
@app_commands.describe(text="Text pattern that indicates registration is closed.")
async def add_indicator(interaction: discord.Interaction, text: str):
    config = read_config()
    current = config.get("CLOSED_INDICATORS", "")
    indicators = [s.strip() for s in current.split(",") if s.strip()]
    if text in indicators:
        await interaction.response.send_message(f"Indicator already exists: `{text}`")
        return
    indicators.append(text)
    write_config("CLOSED_INDICATORS", ",".join(indicators))
    await interaction.response.send_message(f"Indicator added: `{text}`")


@bot.tree.command(name="removeind", description="Remove a closed registration indicator.")
@app_commands.describe(text="Text pattern to remove from closed indicators.")
async def remove_indicator(interaction: discord.Interaction, text: str):
    config = read_config()
    current = config.get("CLOSED_INDICATORS", "")
    indicators = [s.strip() for s in current.split(",") if s.strip()]
    if text not in indicators:
        await interaction.response.send_message(f"Indicator not found: `{text}`")
        return
    indicators.remove(text)
    write_config("CLOSED_INDICATORS", ",".join(indicators))
    await interaction.response.send_message(f"Indicator removed: `{text}`")


@bot.tree.command(name="restart", description="Restart the bot process.")
async def restart_bot(interaction: discord.Interaction):
    await interaction.response.send_message("Restarting...")
    await bot.close()
    os.execv(sys.executable, [sys.executable] + sys.argv)


def run_bot(file_path):
    """Load URLs and start the Discord bot."""
    bot.file_path = file_path
    bot.urls = url.load_urls(file_path)
    bot.run(var.DISCORD_BOT_TOKEN)
