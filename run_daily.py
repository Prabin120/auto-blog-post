import time
import schedule
import subprocess
import threading
import logging
from http.server import HTTPServer, BaseHTTPRequestHandler
from src.blog_post_ai.notifications import send_telegram_message

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("DailyScheduler")

def job():
    logger.info("⏰ Starting Daily SEO Agent Job...")
    send_telegram_message("🤖 **Daily SEO Agent Started**\nStarting research and content generation...")
    
    try:
        # 1. Run Crew
        logger.info("Runing CrewAI...")
        result = subprocess.run(["uv", "run", "run_crew"], capture_output=True, text=True)
        
        if result.returncode != 0:
            logger.error(f"❌ Crew execution failed: {result.stderr}")
            send_telegram_message(f"❌ **Crew Execution Failed**\nLogs:\n```\n{result.stderr[-400:]}\n```")
            return
            
        logger.info("Crew execution completed.")
        
        # 2. Run Upload
        logger.info("Running Upload Script...")
        # running upload_blogs.py with default dir
        upload_result = subprocess.run(["uv", "run", "python", "upload_blogs.py"], capture_output=True, text=True)
        
        logger.info(f"Upload Output: {upload_result.stdout}")
        
        if upload_result.returncode != 0:
            logger.error(f"❌ Upload script failed: {upload_result.stderr}")
            send_telegram_message(f"❌ **Upload Logic Failed**\nLogs:\n```\n{upload_result.stderr[-400:]}\n```")
            
    except Exception as e:
        logger.error(f"🔥 Critical Job Error: {e}")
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
    schedule.every().day.at("08:00").do(job)
    
    logger.info("🚀 Scheduler Initialized. Waiting for 08:00 AM trigger...")
    send_telegram_message("✅ **SEO Agent Scheduler Online**\nWaiting for next scheduled run at 08:00 AM.")

    # Loop
    while True:
        schedule.run_pending()
        time.sleep(60)
