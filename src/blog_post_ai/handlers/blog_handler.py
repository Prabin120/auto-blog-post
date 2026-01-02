import logging
import subprocess
import os
from telegram import Update
from telegram.ext import ContextTypes

logger = logging.getLogger(__name__)

class BlogHandler:
    """Handles on-demand blog generation."""
    
    async def handle_request(self, update: Update, context: ContextTypes.DEFAULT_TYPE, topic: str):
        """Triggers the blog generation process."""
        await update.message.reply_text(
            f"🎬 **Starting blog generation for:** {topic}\n\n"
            "This will take a few minutes as I coordinate my research and writing agents. "
            "I'll notify you once it's ready! 🤖"
        )
        
        # Run the crew in a separate thread/process to avoid blocking the bot
        try:
            # We use main.py's run_crew script via project entry point
            # Passing the topic would require modifying main.py to accept it, 
            # but for now we'll assume it uses the autonomous mode logic or we'll wrap it.
            
            # TODO: Create a specialized job that takes a specific topic
            import sys
            env = os.environ.copy()
            # Ensure 'src' is in PYTHONPATH for the child process
            src_path = os.path.abspath(os.path.join(os.getcwd(), "src"))
            if "PYTHONPATH" in env:
                env["PYTHONPATH"] = f"{src_path}{os.pathsep}{env['PYTHONPATH']}"
            else:
                env["PYTHONPATH"] = src_path

            subprocess.Popen([sys.executable, "-m", "blog_post_ai.main", "run", topic], env=env)
            
        except Exception as e:
            logger.error(f"Failed to start blog crew: {e}")
            await update.message.reply_text("❌ Failed to start the blog generation process.")
