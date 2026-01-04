import logging
import asyncio
import os
import json
import subprocess
from pathlib import Path
from telegram import Update
from telegram.ext import ContextTypes

logger = logging.getLogger(__name__)

class UploadHandler:
    """Handles uploading pending blog posts with real-time updates."""
    
    async def handle_request(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Triggers the blog upload process."""
        await update.message.reply_text(
            "📤 Starting blog upload process...\n\n"
            "I'll check for pending blog posts and upload them to the website."
        )
        
        # Run upload in background thread to avoid blocking bot
        try:
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, self._upload_blogs_background, update)
            
        except Exception as e:
            logger.error(f"Failed to start upload process: {e}")
            await update.message.reply_text("❌ Failed to start blog upload process.")
    
    def _upload_blogs_background(self, update: Update):
        """Upload blogs in background thread with progress updates."""
        try:
            import sys
            sys.path.append(os.path.join(os.getcwd(), "src"))
            from blog_post_ai.notifications import send_telegram_message
            
            # Check if blog-posts directory exists and has files
            blog_dir = Path("blog-posts")
            if not blog_dir.exists():
                send_telegram_message("❌ Blog posts directory not found")
                return
            
            # Count pending blogs
            json_files = list(blog_dir.glob("*.json"))
            if not json_files:
                send_telegram_message("📭 No pending blog posts found to upload")
                return
            
            # Send initial count
            send_telegram_message(f"📊 Found {len(json_files)} pending blog posts to upload")
            
            # Check if upload script exists
            upload_script = Path("upload_blogs.py")
            if not upload_script.exists():
                send_telegram_message("❌ Upload script not found")
                return
            
            # Run upload script and capture output for progress tracking
            result = subprocess.run(
                ["uv", "run", "python", "upload_blogs.py", "--dir", "blog-posts"],
                capture_output=True,
                text=True,
                cwd=os.getcwd()
            )
            
            # Parse upload results from output
            success_count = self._parse_upload_results(result.stdout)
            
            if result.returncode == 0:
                if success_count > 0:
                    send_telegram_message(
                        f"✅ Blog upload completed successfully!\n\n"
                        f"📤 Uploaded: {success_count}/{len(json_files)} blogs"
                    )
                else:
                    send_telegram_message("⚠️ Upload completed but no blogs were uploaded")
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
    
    def _parse_upload_results(self, output: str) -> int:
        """Parse upload script output to count successful uploads."""
        try:
            # Look for success patterns in output
            lines = output.split('\n')
            success_count = 0
            
            for line in lines:
                if '✅ Success: Uploaded' in line:
                    success_count += 1
                elif 'Upload Job Complete' in line:
                    # Extract count from "Upload Job Complete. X/Y uploaded successfully."
                    import re
                    match = re.search(r'(\d+)/(\d+) uploaded successfully', line)
                    if match:
                        success_count = int(match.group(1))
                    break
            
            return success_count
        except:
            return 0
