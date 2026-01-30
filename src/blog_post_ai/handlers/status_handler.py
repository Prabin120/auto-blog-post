import os
import json
import logging
from datetime import datetime
from telegram import Update
from telegram.ext import ContextTypes

logger = logging.getLogger(__name__)

class StatusHandler:
    """Provides status updates on background and manual tasks."""
    
    async def handle_request(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Reports the system status."""
        
        status_file = "logs/scheduler_status.json"
        
        status_msg = "📊 **System Status Report**\n\n"
        
        if os.path.exists(status_file):
            with open(status_file, 'r') as f:
                data = json.load(f)
                last_run = data.get("last_run", "Never")
                status = data.get("status", "Unknown")
                blogs = data.get("blogs_count", 0)
                
                status_msg += f"🕒 **Last Scheduled Run:** {last_run}\n"
                status_msg += f"✅ **Scheduler Status:** {status}\n"
                status_msg += f"📝 **Daily Blogs Generated:** {blogs}\n\n"
        else:
            status_msg += "🕒 Last Scheduled Run: No data found.\n\n"
            
        # Check files in directories
        pending = len(os.listdir("blog-posts")) if os.path.exists("blog-posts") else 0
        uploaded = len(os.listdir("uploaded-blogs")) if os.path.exists("uploaded-blogs") else 0
        
        status_msg += f"📁 **Pending Uploads:** {pending}\n"
        status_msg += f"📤 **Successfully Uploaded:** {uploaded}\n\n"
        
        status_msg += "🚀 **Bot Engine:** Online & Operational"
        
        await update.message.reply_text(status_msg, parse_mode='Markdown')
