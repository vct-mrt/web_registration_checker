import argparse
import sys
from src import log
from src import var
from src import bot


def parse_arguments():
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(description="Check registration status for private trackers.")
    parser.add_argument(
        '-f', '--file',
        default='trackers.txt',
        help='Path to the file containing tracker URLs (one per line).'
    )
    return parser.parse_args()


def process():
    """Main entry point for the application."""
    log.initialize_log_file()
    args = parse_arguments()

    if not var.DISCORD_BOT_TOKEN:
        print("Error: DISCORD_BOT_TOKEN not set in .env file.")
        sys.exit(1)

    print("Starting Registration Checker Bot...\n")
    bot.run_bot(args.file)
