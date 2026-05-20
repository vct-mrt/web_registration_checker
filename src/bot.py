import discord
from discord.ext import commands, tasks
from src import url
from src import var

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)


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


def run_bot(file_path):
    """Load URLs and start the Discord bot."""
    bot.file_path = file_path
    bot.urls = url.load_urls(file_path)
    bot.run(var.DISCORD_BOT_TOKEN)
