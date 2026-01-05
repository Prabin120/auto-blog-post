import logging
import asyncio
import os
import json
import subprocess
import time
from pathlib import Path
from datetime import datetime
from telegram import Update
from telegram.ext import ContextTypes

logger = logging.getLogger(__name__)

class UploadHandler:
    """Handles uploading pending blog posts with real-time updates and tracing."""
    
    def __init__(self):
        self.upload_session_id = None
        self.error_logs_dir = Path("logs/upload_errors")
        self.error_logs_dir.mkdir(parents=True, exist_ok=True)
    
    def _save_error_log(self, error_type: str, error_data: dict):
        """Save detailed error log with traceability."""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            error_filename = f"{self.upload_session_id}_{error_type}_{timestamp}.json"
            error_file_path = self.error_logs_dir / error_filename
            
            error_log = {
                "session_id": self.upload_session_id,
                "timestamp": datetime.now().isoformat(),
                "error_type": error_type,
                "error_data": error_data,
                "system_info": {
                    "working_directory": os.getcwd(),
                    "python_version": os.sys.version,
                    "environment": dict(os.environ)
                }
            }
            
            with open(error_file_path, 'w', encoding='utf-8') as f:
                json.dump(error_log, f, indent=2, default=str)
            
            logger.info(f"[{self.upload_session_id}] Error log saved: {error_filename}")
            
        except Exception as e:
            logger.error(f"[{self.upload_session_id}] Failed to save error log: {e}")
    
    async def handle_request(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Triggers the blog upload process with tracing."""
        # Generate unique session ID for tracking
        self.upload_session_id = f"upload_{int(time.time())}_{update.effective_user.id}"
        
        logger.info(f"[{self.upload_session_id}] Upload request initiated by user {update.effective_user.id}")
        
        # Save initial request info
        self._save_error_log("request_initiated", {
            "user_id": update.effective_user.id,
            "username": update.effective_user.username,
            "message_text": update.message.text if update.message else None
        })
        
        try:
            await update.message.reply_text(
                "📤 Starting blog upload process...\n\n"
                "I'll check for pending blog posts and upload them to the website."
            )
            logger.info(f"[{self.upload_session_id}] Initial message sent to user")
            
        except Exception as e:
            logger.error(f"[{self.upload_session_id}] Failed to send initial message: {e}")
            self._save_error_log("initial_message_failed", {
                "error": str(e),
                "error_type": type(e).__name__
            })
        
        # Run upload in background thread to avoid blocking bot
        try:
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, self._upload_blogs_background, update)
            logger.info(f"[{self.upload_session_id}] Upload process started in background")
            
        except Exception as e:
            logger.error(f"[{self.upload_session_id}] Failed to start upload process: {e}")
            self._save_error_log("background_start_failed", {
                "error": str(e),
                "error_type": type(e).__name__
            })
            try:
                await update.message.reply_text("❌ Failed to start blog upload process.")
            except:
                logger.error(f"[{self.upload_session_id}] Failed to send error message")
    
    def _upload_blogs_background(self, update: Update):
        """Upload blogs in background thread with progress tracking and tracing."""
        logger.info(f"[{self.upload_session_id}] Background upload process started")
        
        try:
            import sys
            sys.path.append(os.path.join(os.getcwd(), "src"))
            from blog_post_ai.notifications import send_telegram_message
            
            # Step 1: Check if blog-posts directory exists
            logger.info(f"[{self.upload_session_id}] Checking blog-posts directory")
            blog_dir = Path("blog-posts")
            if not blog_dir.exists():
                logger.error(f"[{self.upload_session_id}] Blog posts directory not found")
                self._save_error_log("directory_not_found", {
                    "directory": str(blog_dir),
                    "working_directory": os.getcwd()
                })
                send_telegram_message("❌ Blog posts directory not found")
                return
            
            # Step 2: Count pending blogs
            logger.info(f"[{self.upload_session_id}] Scanning for JSON files in blog-posts/")
            json_files = list(blog_dir.glob("*.json"))
            logger.info(f"[{self.upload_session_id}] Found {len(json_files)} JSON files")
            
            if not json_files:
                logger.info(f"[{self.upload_session_id}] No pending blogs found")
                self._save_error_log("no_blogs_found", {
                    "directory": str(blog_dir),
                    "files_scanned": []
                })
                send_telegram_message("📭 No pending blog posts found to upload")
                return
            
            # Log file details
            file_details = []
            for i, file in enumerate(json_files, 1):
                file_info = {
                    "index": i,
                    "name": file.name,
                    "size": file.stat().st_size,
                    "modified": datetime.fromtimestamp(file.stat().st_mtime).isoformat()
                }
                file_details.append(file_info)
                logger.info(f"[{self.upload_session_id}] File {i}: {file.name} ({file.stat().st_size} bytes)")
            
            # Save file inventory
            self._save_error_log("file_inventory", {
                "total_files": len(json_files),
                "files": file_details
            })
            
            # Send initial count
            try:
                send_telegram_message(f"📊 Found {len(json_files)} pending blog posts to upload")
                logger.info(f"[{self.upload_session_id}] Sent count notification to user")
            except Exception as e:
                logger.error(f"[{self.upload_session_id}] Failed to send count notification: {e}")
                self._save_error_log("count_notification_failed", {
                    "error": str(e),
                    "error_type": type(e).__name__
                })
            
            # Step 3: Check if upload script exists
            logger.info(f"[{self.upload_session_id}] Checking upload script availability")
            upload_script = Path("upload_blogs.py")
            if not upload_script.exists():
                logger.error(f"[{self.upload_session_id}] Upload script not found")
                self._save_error_log("script_not_found", {
                    "script_path": str(upload_script),
                    "working_directory": os.getcwd()
                })
                send_telegram_message("❌ Upload script not found")
                return
            
            # Step 4: Run upload script with tracing
            logger.info(f"[{self.upload_session_id}] Starting upload script execution")
            start_time = time.time()
            
            result = subprocess.run(
                ["uv", "run", "python", "upload_blogs.py", "--dir", "blog-posts"],
                capture_output=True,
                text=True,
                cwd=os.getcwd()
            )
            
            execution_time = time.time() - start_time
            logger.info(f"[{self.upload_session_id}] Upload script completed in {execution_time:.2f} seconds")
            logger.info(f"[{self.upload_session_id}] Return code: {result.returncode}")
            
            # Save execution details
            execution_data = {
                "command": ["uv", "run", "python", "upload_blogs.py", "--dir", "blog-posts"],
                "execution_time_seconds": execution_time,
                "return_code": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "working_directory": os.getcwd()
            }
            
            self._save_error_log("script_execution", execution_data)
            
            # Log output (truncated if too long)
            if result.stdout:
                stdout_preview = result.stdout[:500] + "..." if len(result.stdout) > 500 else result.stdout
                logger.info(f"[{self.upload_session_id}] STDOUT: {stdout_preview}")
            
            if result.stderr:
                stderr_preview = result.stderr[:500] + "..." if len(result.stderr) > 500 else result.stderr
                logger.error(f"[{self.upload_session_id}] STDERR: {stderr_preview}")
            
            # Step 5: Parse and report results
            logger.info(f"[{self.upload_session_id}] Parsing upload results")
            success_count = self._parse_upload_results(result.stdout)
            logger.info(f"[{self.upload_session_id}] Parsed success count: {success_count}")
            
            # Save parsing results
            self._save_error_log("results_parsing", {
                "raw_output": result.stdout,
                "success_count": success_count,
                "total_files": len(json_files)
            })
            
            if result.returncode == 0:
                if success_count > 0:
                    logger.info(f"[{self.upload_session_id}] Upload successful: {success_count}/{len(json_files)} blogs")
                    self._save_error_log("upload_success", {
                        "success_count": success_count,
                        "total_files": len(json_files),
                        "success_rate": success_count / len(json_files)
                    })
                    try:
                        send_telegram_message(
                            f"✅ Blog upload completed successfully!\n\n"
                            f"📤 Uploaded: {success_count}/{len(json_files)} blogs"
                        )
                    except Exception as e:
                        logger.error(f"[{self.upload_session_id}] Failed to send success message: {e}")
                        self._save_error_log("success_notification_failed", {
                            "error": str(e),
                            "error_type": type(e).__name__
                        })
                else:
                    logger.warning(f"[{self.upload_session_id}] Upload completed but no blogs were uploaded")
                    self._save_error_log("no_uploads_successful", {
                        "success_count": 0,
                        "total_files": len(json_files),
                        "script_return_code": result.returncode
                    })
                    try:
                        send_telegram_message("⚠️ Upload completed but no blogs were uploaded")
                    except Exception as e:
                        logger.error(f"[{self.upload_session_id}] Failed to send warning message: {e}")
                        self._save_error_log("warning_notification_failed", {
                            "error": str(e),
                            "error_type": type(e).__name__
                        })
            else:
                logger.error(f"[{self.upload_session_id}] Upload script failed with return code {result.returncode}")
                error_msg = result.stderr[-500:] if result.stderr else "Unknown error"
                
                # Save detailed failure information
                self._save_error_log("upload_script_failed", {
                    "return_code": result.returncode,
                    "stderr": result.stderr,
                    "stdout": result.stdout,
                    "error_message": error_msg,
                    "execution_details": execution_data
                })
                
                try:
                    send_telegram_message(f"❌ Blog upload failed:\n{error_msg}")
                except Exception as e:
                    logger.error(f"[{self.upload_session_id}] Failed to send error message: {e}")
                    self._save_error_log("error_notification_failed", {
                        "error": str(e),
                        "error_type": type(e).__name__
                    })
                
        except Exception as e:
            logger.error(f"[{self.upload_session_id}] Upload background process failed: {e}")
            self._save_error_log("background_process_failed", {
                "error": str(e),
                "error_type": type(e).__name__,
                "traceback": str(e.__traceback__) if e.__traceback__ else None
            })
            try:
                from blog_post_ai.notifications import send_telegram_message
                send_telegram_message(f"❌ Upload process error: {str(e)}")
            except Exception as e2:
                logger.error(f"[{self.upload_session_id}] Failed to send error notification: {e2}")
                self._save_error_log("notification_failed", {
                    "primary_error": str(e),
                    "notification_error": str(e2),
                    "primary_error_type": type(e).__name__,
                    "notification_error_type": type(e2).__name__
                })
        
        finally:
            logger.info(f"[{self.upload_session_id}] Upload process completed")
            self._save_error_log("process_completed", {
                "completion_time": datetime.now().isoformat()
            })
    
    def _parse_upload_results(self, output: str) -> int:
        """Parse upload script output to count successful uploads with tracing."""
        logger.debug(f"[{self.upload_session_id}] Parsing upload results from output")
        
        try:
            # Look for success patterns in output
            lines = output.split('\n')
            success_count = 0
            
            for i, line in enumerate(lines, 1):
                if '✅ Success: Uploaded' in line:
                    success_count += 1
                    logger.debug(f"[{self.upload_session_id}] Found success pattern in line {i}: {line.strip()}")
                elif 'Upload Job Complete' in line:
                    # Extract count from "Upload Job Complete. X/Y uploaded successfully."
                    import re
                    match = re.search(r'(\d+)/(\d+) uploaded successfully', line)
                    if match:
                        success_count = int(match.group(1))
                        logger.debug(f"[{self.upload_session_id}] Extracted count from completion line: {success_count}")
                    break
            
            logger.info(f"[{self.upload_session_id}] Final parsed success count: {success_count}")
            return success_count
        except Exception as e:
            logger.error(f"[{self.upload_session_id}] Error parsing upload results: {e}")
            return 0
