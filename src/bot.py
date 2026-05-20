import discord
from discord.ext import commands, tasks
from src import url
from src import var
import importlib
import os
import sys
from dotenv import dotenv_values

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents, help_command=None)


@bot.event
async def on_ready():
    print(f"Bot connected as {bot.user} (ID: {bot.user.id})")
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


@bot.command(name="refresh")
async def refresh(ctx):
    """Reload URLs from file and run an immediate registration check."""
    try:
        bot.urls = url.load_urls(bot.file_path)
    except (FileNotFoundError, ValueError) as e:
        await ctx.send(f"Failed to reload URLs: {e}")
        return

    await ctx.send(f"Reloaded **{len(bot.urls)}** URL(s). Running check now...")
    url.check_registration(bot.urls)
    await ctx.send(f"Check complete for **{len(bot.urls)}** URL(s). Open registrations (if any) were alerted via webhook.")


@bot.command(name="add")
async def add(ctx, new_url: str):
    """Add a URL to the tracker file and reload the list."""
    try:
        success, message = url.add_url(bot.file_path, new_url)
    except (FileNotFoundError, ValueError) as e:
        await ctx.send(f"Error accessing tracker file: {e}")
        return

    await ctx.send(message)

    if success:
        try:
            bot.urls = url.load_urls(bot.file_path)
        except (FileNotFoundError, ValueError) as e:
            await ctx.send(f"URL was added but failed to reload list: {e}")


@bot.command(name="remove")
async def remove(ctx, target_url: str):
    """Remove a URL from the tracker file and reload the list."""
    try:
        success, message = url.remove_url(bot.file_path, target_url)
    except (FileNotFoundError, ValueError) as e:
        await ctx.send(f"Error accessing tracker file: {e}")
        return

    await ctx.send(message)

    if success:
        try:
            bot.urls = url.load_urls(bot.file_path)
        except (FileNotFoundError, ValueError) as e:
            await ctx.send(f"URL was removed but failed to reload list: {e}")


@bot.command(name="list")
async def list_urls(ctx):
    """Show all currently monitored URLs."""
    if not bot.urls:
        await ctx.send("No URLs are currently being monitored.")
        return

    embed = discord.Embed(
        title="Monitored Trackers",
        color=discord.Color.blue(),
    )
    embed.description = "\n".join(f"`{u}`" for u in bot.urls)
    embed.set_footer(text=f"{len(bot.urls)} tracker(s) | checks every {var.CHECK_INTERVAL_HOURS}h")
    await ctx.send(embed=embed)


@bot.command(name="config")
async def show_config(ctx):
    """Display current configuration."""
    config = read_config()
    embed = discord.Embed(title="Current Configuration", color=discord.Color.blue())
    for key, value in config.items():
        display_value = value if value else "(empty)"
        embed.add_field(name=key, value=f"`{display_value}`", inline=False)
    await ctx.send(embed=embed)


@bot.command(name="setconfig")
async def set_config(ctx, key: str, *, value: str):
    """Set a configuration value. Usage: !setconfig KEY value"""
    config = read_config()
    key = key.upper()
    if key not in config:
        await ctx.send(f"Unknown config key: `{key}`")
        return
    write_config(key, value)
    await ctx.send(f"`{key}` set to `{value}`.")
    if key == "CHECK_INTERVAL_HOURS":
        scheduled_check.change_interval(hours=int(value))
        await ctx.send(f"Scheduler updated to every {value} hours.")


@bot.command(name="interval")
async def set_interval(ctx, hours: int):
    """Set check interval in hours. Usage: !interval 4"""
    if hours < 1:
        await ctx.send("Interval must be at least 1 hour.")
        return
    write_config("CHECK_INTERVAL_HOURS", str(hours))
    scheduled_check.change_interval(hours=hours)
    await ctx.send(f"Check interval set to {hours} hours.")


@bot.command(name="timezone")
async def set_timezone(ctx, *, tz: str):
    """Set timezone. Usage: !timezone Europe/Paris"""
    try:
        from pytz import timezone
        timezone(tz)
    except Exception:
        await ctx.send(f"Invalid timezone: `{tz}`")
        return
    write_config("TIMEZONE", tz)
    await ctx.send(f"Timezone set to `{tz}`.")


@bot.command(name="indicators")
async def show_indicators(ctx):
    """Show current closed registration indicators."""
    config = read_config()
    indicators = [s.strip() for s in config.get("CLOSED_INDICATORS", "").split(",")]
    embed = discord.Embed(title="Closed Indicators", color=discord.Color.orange())
    for i, ind in enumerate(indicators, 1):
        embed.add_field(name=f"#{i}", value=f"`{ind}`", inline=False)
    await ctx.send(embed=embed)


@bot.command(name="addind")
async def add_indicator(ctx, *, text: str):
    """Add a closed registration indicator. Usage: !addind registration closed"""
    config = read_config()
    current = config.get("CLOSED_INDICATORS", "")
    indicators = [s.strip() for s in current.split(",") if s.strip()]
    if text in indicators:
        await ctx.send(f"Indicator already exists: `{text}`")
        return
    indicators.append(text)
    write_config("CLOSED_INDICATORS", ",".join(indicators))
    await ctx.send(f"Indicator added: `{text}`")


@bot.command(name="removeind")
async def remove_indicator(ctx, *, text: str):
    """Remove a closed registration indicator. Usage: !removeind registration closed"""
    config = read_config()
    current = config.get("CLOSED_INDICATORS", "")
    indicators = [s.strip() for s in current.split(",") if s.strip()]
    if text not in indicators:
        await ctx.send(f"Indicator not found: `{text}`")
        return
    indicators.remove(text)
    write_config("CLOSED_INDICATORS", ",".join(indicators))
    await ctx.send(f"Indicator removed: `{text}`")


@bot.command(name="restart")
async def restart_bot(ctx):
    """Restart the bot process."""
    await ctx.send("Restarting...")
    await bot.close()
    os.execv(sys.executable, [sys.executable] + sys.argv)


@bot.command(name="help")
async def help_commands(ctx):
    """Show all available commands."""
    embed = discord.Embed(title="Available Commands", color=discord.Color.green())
    cmds = [
        ("!refresh", "Reload URLs and run a check"),
        ("!add <url>", "Add a tracker URL"),
        ("!remove <url>", "Remove a tracker URL"),
        ("!list", "Show all monitored URLs"),
        ("!config", "Show current configuration"),
        ("!setconfig <KEY> <value>", "Change a config value"),
        ("!interval <hours>", "Set check interval"),
        ("!timezone <tz>", "Set timezone"),
        ("!indicators", "Show closed indicators"),
        ("!addind <text>", "Add a closed indicator"),
        ("!removeind <text>", "Remove a closed indicator"),
        ("!restart", "Restart the bot"),
        ("!help", "Show this help"),
    ]
    for name, desc in cmds:
        embed.add_field(name=name, value=desc, inline=False)
    await ctx.send(embed=embed)


def run_bot(file_path):
    """Load URLs and start the Discord bot."""
    bot.file_path = file_path
    bot.urls = url.load_urls(file_path)
    bot.run(var.DISCORD_BOT_TOKEN)
