import os
import logging
import asyncio
import threading
from typing import Dict, List
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters
)

from .linkedin_manager import LinkedInManager
from .ai_intent import get_intent_detector
from .handlers import LinkedInHandler, BlogHandler, StatusHandler, GeneralHandler, UploadHandler
from .tools.telegram_tool import handle_user_reply, get_pending_question

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger("MasterBot")

class MasterBot:
    """AI-Powered Master Bot for SEO Agent management."""
    
    def __init__(self):
        self.token = os.getenv("TELEGRAM_BOT_TOKEN")
        if not self.token:
            raise ValueError("TELEGRAM_BOT_TOKEN must be set")
            
        self.linkedin_manager = LinkedInManager()
        self.intent_detector = get_intent_detector()
        
        # Initialize handlers
        self.li_handler = LinkedInHandler(self.linkedin_manager)
        self.blog_handler = BlogHandler()
        self.upload_handler = UploadHandler()
        self.status_handler = StatusHandler()
        self.gen_handler = GeneralHandler()
        
        # Session storage: user_id -> context data
        self.sessions: Dict[int, Dict] = {}

    def get_session(self, user_id: int) -> Dict:
        if user_id not in self.sessions:
            self.sessions[user_id] = {
                "history": [],
                "state": "idle",
                "access_token": os.getenv("LINKEDIN_ACCESS_TOKEN"), # Temporary fallback
                "linkedin_sub": os.getenv("LINKEDIN_USER_SUB")
            }
        return self.sessions[user_id]

    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        welcome = (
            "🤖 **Welcome to the Master SEO Bot!**\n\n"
            "I'm your intelligent assistant. You can chat with me naturally:\n"
            "• 'Post to LinkedIn about X'\n"
            "• 'Write a blog about Y'\n"
            "• 'What's the status of the scheduler?'\n"
            "• Use /auth to link your LinkedIn account.\n\n"
            "How can I help you today?"
        )
        await update.message.reply_text(welcome, parse_mode='Markdown')

    async def auth(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Generates LinkedIn Auth URL."""
        auth_url = self.linkedin_manager.get_auth_url()
        instructions = (
            "🔗 **LinkedIn Authentication**\n\n"
            "1. Click the link below and log in.\n"
            "2. You will be redirected to a 'localhost' page that fails to load.\n"
            "3. **Copy the code** from the URL (e.g., `?code=AQ...`).\n"
            "4. Send the code back to me here.\n\n"
            f"[Login to LinkedIn]({auth_url})"
        )
        await update.message.reply_text(instructions, parse_mode='Markdown')

    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        text = update.message.text
        session = self.get_session(user_id)
        
        # 1. Check if this is a reply to an agent verification tool
        if handle_user_reply(user_id, text):
            # The tool logic already handled setting the event
            await update.message.reply_text("✅ Input received. Processing...")
            return

        # 1.5 Check if this looks like a LinkedIn Auth Code (usually starts with AQ)
        if len(text) > 20 and (text.startswith("AQ") or "code=" in text):
            code = text.split("code=")[1].split("&")[0] if "code=" in text else text
            await update.message.reply_text("🔄 Exchanging code for token...")
            
            # Using a try/except to capture specific error messages from the manager
            try:
                token = self.linkedin_manager.get_access_token(code)
                if token:
                    profile = self.linkedin_manager.get_user_profile(token)
                    sub = profile.get('sub') if profile else None
                    
                    if sub:
                        success_msg = (
                            "✅ **Authentication Successful!**\n\n"
                            "Add these to your `.env` file on the VM:\n\n"
                            f"`LINKEDIN_ACCESS_TOKEN={token}`\n\n"
                            f"`LINKEDIN_USER_SUB={sub}`\n\n"
                            "Restart your supervisor after adding them."
                        )
                        await update.message.reply_text(success_msg, parse_mode='Markdown')
                        # Update session
                        session["access_token"] = token
                        session["linkedin_sub"] = sub
                        return
                    else:
                        await update.message.reply_text("❌ Token obtained, but failed to retrieve user profile (sub ID). Check logs.")
                else:
                    await update.message.reply_text("❌ Failed to exchange code for token. This usually happens if the code is expired or the Redirect URI doesn't match your LinkedIn App settings.")
            except Exception as e:
                await update.message.reply_text(f"❌ Error during exchange: {str(e)}")
            return

        # 2. Check if user is in a specific interactive state (like editing)
        if session["state"] == "waiting_for_li_edit":
            session["state"] = "idle"
            self.li_handler.drafts[user_id]["draft"] = text
            await self.li_handler.handle_request(update, context, self.li_handler.drafts[user_id]["topic"])
            return

        # 3. Conversational Intent Detection (Agentic)
        try:
            loop = asyncio.get_event_loop()
            intent_result = await loop.run_in_executor(
                None, 
                self.intent_detector.detect_intent, 
                text, 
                user_id, 
                session["history"]
            )
        except Exception as e:
            logger.error(f"Intent detection failed: {e}")
            await update.message.reply_text("⚠️ I'm having trouble understanding that. Could you try rephrasing?")
            return
        
        # Log to history
        session["history"].append({"role": "user", "content": text})
        
        # 4. Route based on intent
        if intent_result.intent == "linkedin_post":
            await self.li_handler.handle_request(update, context, intent_result.topic or text, session["history"])
            
        elif intent_result.intent == "linkedin_direct_post":
            # Extract the post text from the message
            post_text = text
            # Remove common prefixes like "post this:", "share:", etc.
            import re
            patterns = [
                r'(?i)post\s+(?:this)?[:\s]*(.+)',
                r'(?i)share\s+(?:this)?[:\s]*(.+)',
                r'(?i)linkedin\s+(?:post)?[:\s]*(.+)',
                r'(?i)just\s+post[:\s]*(.+)',
            ]
            for pattern in patterns:
                match = re.search(pattern, text)
                if match:
                    post_text = match.group(1).strip()
                    break
            
            await self.li_handler.handle_request(update, context, "Direct Post", session["history"], direct_text=post_text)
            
        elif intent_result.intent == "blog_generation":
            await self.blog_handler.handle_request(update, context, intent_result.topic or text)
            
        elif intent_result.intent == "blog_upload":
            await self.upload_handler.handle_request(update, context)
            
        elif intent_result.intent == "status_check":
            await self.status_handler.handle_request(update, context)
            
        elif intent_result.intent == "unclear":
            clarification = self.intent_detector.generate_clarification(text, session["history"])
            await update.message.reply_text(clarification)
            
        else: # general_question or generic AI response
            ai_resp = await self.gen_handler.handle_request(update, context, text, session["history"])
            if ai_resp:
                session["history"].append({"role": "assistant", "content": ai_resp})

        # Trim history
        if len(session["history"]) > 10:
            session["history"] = session["history"][-10:]

    async def handle_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        user_id = update.effective_user.id
        session = self.get_session(user_id)
        
        if query.data.startswith("li_"):
            new_state = await self.li_handler.handle_callback(update, context, session)
            if new_state:
                session["state"] = new_state

    async def check_pending_tool_questions(self, context: ContextTypes.DEFAULT_TYPE):
        """Background task to check if an agent tool has a question for a user."""
        for user_id in list(self.sessions.keys()):
            question = get_pending_question(user_id)
            if question:
                try:
                    await context.bot.send_message(
                        chat_id=user_id,
                        text=f"❓ **Agent Requesting Verification:**\n\n{question}\n\n"
                             "Please reply to this message with your answer.",
                        parse_mode='Markdown'
                    )
                except Exception as e:
                    logger.error(f"Failed to send tool question to {user_id}: {e}")

    def run(self):
        application = Application.builder().token(self.token).build()
        
        application.add_handler(CommandHandler("start", self.start))
        application.add_handler(CommandHandler("auth", self.auth))
        application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))
        application.add_handler(CallbackQueryHandler(self.handle_callback))
        
        # Run background checker for tool interactions every 5 seconds
        job_queue = application.job_queue
        if job_queue:
            job_queue.run_repeating(self.check_pending_tool_questions, interval=5)
        
        logger.info("Master Bot is running...")
        application.run_polling()

def run_master_bot():
    bot = MasterBot()
    bot.run()

if __name__ == "__main__":
    run_master_bot()
