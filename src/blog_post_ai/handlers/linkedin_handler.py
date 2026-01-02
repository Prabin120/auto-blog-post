import logging
import os
import asyncio
from typing import Dict, Optional
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

from ..linkedin_manager import LinkedInManager
from ..ai_intent import AIIntentDetector
# Import our new tool interaction logic
from ..tools.telegram_tool import handle_user_reply

logger = logging.getLogger(__name__)

class LinkedInHandler:
    """Handles LinkedIn posting workflow via conversational AI."""
    
    def __init__(self, linkedin_manager: LinkedInManager):
        self.linkedin_manager = linkedin_manager
        # Mapping of user_id to their current drafting state
        self.drafts: Dict[int, Dict] = {}

    async def handle_request(self, update: Update, context: ContextTypes.DEFAULT_TYPE, topic: str, history: Optional[list] = None):
        """Processes a LinkedIn post request."""
        user_id = update.effective_user.id
        
        # Format context from history
        context_str = "None"
        if history:
            context_str = "\n".join([
                f"{msg['role']}: {msg['content']}" 
                for msg in history[-5:]
            ])

        await update.message.reply_text(f"🤖 **Drafting LinkedIn post about:** {topic}...")
        
        # We need to run the crew in a separate thread because it's blocking
        # but for now, we'll run it and await a wrapper.
        # In a real app, use an async task queue.
        
        try:
            from ..crew import BlogPostAi
            from ..tools.telegram_tool import AskUserTool
            
            # Initialize crew
            crew_instance = BlogPostAi()
            
            # Get the agent and add the tool dynamically with user_id
            manager_agent = crew_instance.linkedin_manager()
            manager_agent.tools = [AskUserTool(user_id=user_id)]
            
            # Create a localized crew with the updated agent
            local_crew = crew_instance.linkedin_crew()
            local_crew.agents = [manager_agent] 
            
            # Run in a thread to not block the bot loop
            def run_crew():
                return local_crew.kickoff(inputs={
                    "topic": topic,
                    "context": context_str
                })

            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(None, run_crew)
            
            draft_text = str(result)
            
            self.drafts[user_id] = {
                "topic": topic,
                "draft": draft_text
            }
            
            keyboard = [
                [
                    InlineKeyboardButton("✅ Approve & Post", callback_data="li_approve"),
                    InlineKeyboardButton("✏️ Edit", callback_data="li_edit")
                ],
                [InlineKeyboardButton("❌ Cancel", callback_data="li_cancel")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.message.reply_text(
                f"📝 **Draft Post:**\n\n{draft_text}\n\n"
                "Would you like me to post this?",
                reply_markup=reply_markup,
                parse_mode='Markdown'
            )
        except Exception as e:
            logger.error(f"LinkedIn crew failed: {e}")
            await update.message.reply_text(f"❌ Failed to generate draft: {str(e)}")

    async def handle_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE, session_data: Dict):
        """Handles button clicks for LinkedIn posts."""
        query = update.callback_query
        user_id = update.effective_user.id
        action = query.data
        
        if action == "li_approve":
            draft = self.drafts.get(user_id, {}).get("draft")
            if not draft:
                await query.edit_message_text("❌ Error: Draft not found. Please try again.")
                return
            
            await query.edit_message_text("🚀 Posting to LinkedIn...")
            
            # Use credentials from session_data
            token = session_data.get("access_token")
            sub = session_data.get("linkedin_sub")
            
            if not token or not sub:
                # If not in session, check environment as fallback for demo
                token = os.getenv("LINKEDIN_ACCESS_TOKEN")
                sub = os.getenv("LINKEDIN_USER_SUB")
                
            if not token or not sub:
                await query.edit_message_text("❌ Authentication error. Use /auth to reconnect.")
                return
            
            # Since create_post might be blocking, ideally run in executor too
            post_url = self.linkedin_manager.create_post(draft, token, sub)
            
            if post_url:
                await query.edit_message_text(
                    f"✅ **Successfully posted!**\n\n🔗 {post_url}",
                    parse_mode='Markdown'
                )
            else:
                await query.edit_message_text("❌ Failed to post. Please check logs.")
                
            self.drafts.pop(user_id, None)

        elif action == "li_edit":
            await query.edit_message_text("✏️ Please send me the updated version of the post.")
            # The master bot will need to route the next message to this handler's edit logic
            return "waiting_for_li_edit"

        elif action == "li_cancel":
            await query.edit_message_text("❌ LinkedIn post cancelled.")
            self.drafts.pop(user_id, None)
