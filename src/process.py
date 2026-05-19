import argparse
import sys
import schedule
import time
from src import log
from src import url
from src import var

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
    # Initialize
    log.initialize_log_file()
    args = parse_arguments()

    # Load URLs
    urls = url.load_urls(args.file)

    if not urls:
        print("No URLs found to check. Exiting.")
        sys.exit(1)

    # Run the check immediately
    print("Starting Check Registration\n")
    url.check_registration(urls)

    # Schedule the job to run periodically
    schedule.every(var.CHECK_INTERVAL_HOURS).hours.do(url.check_registration, urls)

    # Run the scheduler
    try:
        while True:
            schedule.run_pending()
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nScheduler stopped.")
        sys.exit(0)
