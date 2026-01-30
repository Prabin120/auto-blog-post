import os
import logging
from crewai import LLM
from telegram import Update
from telegram.ext import ContextTypes

logger = logging.getLogger(__name__)

# Initialize LLM for general chat
chat_llm = LLM(
    model=os.getenv("MODEL", "openrouter/google/gemini-2.0-flash-exp:free"),
    api_key=os.getenv("OPENROUTER_API_KEY"),
    temperature=0.7
)

class GeneralHandler:
    """Handles general conversational questions using AI."""
    
    async def handle_request(self, update: Update, context: ContextTypes.DEFAULT_TYPE, message: str, chat_history: list):
        """Generates an AI response for general messages."""
        
        # Format history for LLM
        messages = chat_history[-5:] # Last 5 messages for context
        messages.append({"role": "user", "content": message})
        
        system_prompt = (
            "You are a helpful AI assistant for a specialized SEO and content agent platform. "
            "You help users manage LinkedIn posts, blog generation, and technical questions. "
            "Keep your responses concise, professional, and friendly."
        )
        
        full_messages = [{"role": "system", "content": system_prompt}] + messages
        
        try:
            # Send typing action
            await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")
            
            response = chat_llm.call(full_messages)
            
            await update.message.reply_text(response.strip())
            return response.strip()
            
        except Exception as e:
            logger.error(f"General chat failed: {e}")
            await update.message.reply_text("I'm having trouble processing that right now. Could you try again?")
            return None
