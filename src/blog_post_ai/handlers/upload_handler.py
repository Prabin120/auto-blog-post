import logging
import asyncio
import os
from pathlib import Path
from telegram import Update
from telegram.ext import ContextTypes

logger = logging.getLogger(__name__)

class UploadHandler:
    """Handles uploading pending blog posts."""
    
    async def handle_request(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Triggers the blog upload process."""
        await update.message.reply_text(
            "📤 Starting blog upload process...\n\n"
            "I'll check for pending blog posts and upload them to the website."
        )
        
        # Run upload in background thread to avoid blocking bot
        try:
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, self._upload_blogs_background)
            
        except Exception as e:
            logger.error(f"Failed to start upload process: {e}")
            await update.message.reply_text("❌ Failed to start blog upload process.")
    
    def _upload_blogs_background(self):
        """Upload blogs in background thread."""
        try:
            # Import upload function
            import sys
            sys.path.append(os.path.join(os.getcwd(), "src"))
            from blog_post_ai.notifications import send_telegram_message
            
            # Check if upload script exists
            upload_script = Path("upload_blogs.py")
            if not upload_script.exists():
                send_telegram_message("❌ Upload script not found")
                return
            
            # Run upload script
            import subprocess
            result = subprocess.run(
                ["uv", "run", "python", "upload_blogs.py", "--dir", "blog-posts"],
                capture_output=True,
                text=True,
                cwd=os.getcwd()
            )
            
            if result.returncode == 0:
                send_telegram_message("✅ Blog upload process completed successfully!")
            else:
                error_msg = result.stderr[-500:] if result.stderr else "Unknown error"
                send_telegram_message(f"❌ Blog upload failed:\n{error_msg}")
                
        except Exception as e:
            logger.error(f"Upload background process failed: {e}")
            try:
                from blog_post_ai.notifications import send_telegram_message
                send_telegram_message(f"❌ Upload process error: {str(e)}")
            except:
                pass
