import sys
import os
import time
import threading
import logging

# Add src to path so blog_post_ai can be imported
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from dotenv import load_dotenv
load_dotenv()

from blog_post_ai.master_bot import run_master_bot

# Mock run_daily runner to avoid duplicate loop logic if necessary, 
# but we can just import the job and loop it here or run the file.
from run_daily import job as daily_job, run_server

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("Supervisor")

def run_scheduler():
    """Runs the daily scheduler logic."""
    import schedule
    
    # Run the health server in a sub-thread
    server_thread = threading.Thread(target=run_server, daemon=True)
    server_thread.start()
    
    # Schedule the job
    schedule.every().day.at("08:00").do(daily_job)
    
    logger.info("Scheduler thread started. Waiting for 08:00 AM...")
    
    while True:
        schedule.run_pending()
        time.sleep(60)

if __name__ == "__main__":
    logger.info("Initializing Master Supervisor...")
    
    # 1. Start Scheduler Thread
    scheduler_thread = threading.Thread(target=run_scheduler, daemon=True)
    scheduler_thread.start()
    
    # 2. Start Master Bot (This usually blocks)
    try:
        logger.info("Starting Master Bot interface...")
        run_master_bot()
    except KeyboardInterrupt:
        logger.info("Supervisor shutting down...")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Critical error in Master Bot: {e}")
        time.sleep(10)
        sys.exit(1)

