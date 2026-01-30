import json
import os
import sys
import time
import schedule
import subprocess
import threading
import logging
from datetime import datetime
from http.server import HTTPServer, BaseHTTPRequestHandler

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from dotenv import load_dotenv
load_dotenv()

from blog_post_ai.notifications import send_telegram_message

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("DailyScheduler")

STATUS_FILE = "logs/scheduler_status.json"

def save_status(status, blogs_count=0):
    try:
        os.makedirs("logs", exist_ok=True)
        with open(STATUS_FILE, 'w') as f:
            json.dump({
                "last_run": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "status": status,
                "blogs_count": blogs_count
            }, f)
    except Exception as e:
        logger.error(f"Failed to save status: {e}")

def job():
    logger.info("⏰ Starting Daily SEO Agent Job...")
    save_status("Running")
    send_telegram_message("🤖 **Daily SEO Agent Started**\nStarting research and content generation...")

    
    try:
        # 1. Run Crew
        logger.info("Runing CrewAI...")
        result = subprocess.run(["uv", "run", "run_crew"], capture_output=True, text=True)
        
        if result.returncode != 0:
            logger.error(f"❌ Crew execution failed: {result.stderr}")
            save_status("Failed (Crew)")
            send_telegram_message(f"❌ **Crew Execution Failed**\nLogs:\n```\n{result.stderr[-400:]}\n```")
            return
            
        logger.info(f"Crew execution completed. Output:\n{result.stdout}")
        
        # 2. Run Upload
        logger.info("Running Upload Script...")
        # running upload_blogs.py with default dir
        upload_result = subprocess.run(["uv", "run", "python", "upload_blogs.py"], capture_output=True, text=True)
        
        logger.info(f"Upload Output: {upload_result.stdout}")
        
        if upload_result.returncode != 0:
            logger.error(f"❌ Upload script failed: {upload_result.stderr}")
            save_status("Failed (Upload)")
            send_telegram_message(f"❌ **Upload Logic Failed**\nLogs:\n```\n{upload_result.stderr[-400:]}\n```")
        else:
            save_status("Success")
            
    except Exception as e:
        logger.error(f"🔥 Critical Job Error: {e}")
        save_status(f"Error: {str(e)}")
        send_telegram_message(f"🔥 **Critical Scheduler Error**: {e}")

# --- Health Check Server (Port 8010) ---
class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(b'{"status": "healthy", "service": "seo-agent-scheduler"}')

def run_server():
    port = 8010
    server = HTTPServer(('0.0.0.0', port), HealthHandler)
    logger.info(f"🏥 Health check server running on port {port}")
    server.serve_forever()

if __name__ == "__main__":
    # Start Health Server in background thread
    server_thread = threading.Thread(target=run_server, daemon=True)
    server_thread.start()

    # Schedule Job
    # Default to 08:00 AM every day. 
    # Can be configured via env var in future if needed.
    # For testing: run every 2 minutes
    # schedule.every(2).minutes.do(job)
    schedule.every().day.at("08:00").do(job)
    
    logger.info("🚀 Scheduler Initialized. Waiting for 08:00 AM...")
    send_telegram_message("✅ **SEO Agent Scheduler Online**\nWaiting for 08:00 AM...")

    # Loop
    while True:
        schedule.run_pending()
        time.sleep(60)
