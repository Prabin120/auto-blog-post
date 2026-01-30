import time
import logging
from typing import Dict, Any, Optional
from crewai.tools import BaseTool
from pydantic import Field

logger = logging.getLogger(__name__)

# Global storage for tool communication
# user_id -> {"event": threading.Event, "question": str, "response": str}
pending_interactions: Dict[int, Dict[str, Any]] = {}

class AskUserTool(BaseTool):
    name: str = "ask_user_for_verification"
    description: str = (
        "Useful when you need to verify something with the user or need their input "
        "before proceeding. It sends a message to the user via Telegram and waits for their reply."
    )
    user_id: int = Field(..., description="The Telegram user ID to ask")

    def _run(self, question: str) -> str:
        """Sends a question to the user and waits for a response."""
        import threading
        
        logger.info(f"Agent asking user {self.user_id}: {question}")
        
        # Setup the interaction
        event = threading.Event()
        interaction = {
            "event": event,
            "question": question,
            "response": None,
            "active": True
        }
        
        pending_interactions[self.user_id] = interaction
        
        # The MasterBot will detect this 'active' interaction and send the message, 
        # then wait for the user's next text message to set the 'response' and 'event'.
        
        # Timeout after 5 minutes to prevent infinite hangs
        wait_successful = event.wait(timeout=300)
        
        if not wait_successful:
            pending_interactions.pop(self.user_id, None)
            return "Error: User did not respond within 5 minutes. Please proceed with caution or retry."
        
        response = interaction.get("response", "No response received.")
        pending_interactions.pop(self.user_id, None)
        
        logger.info(f"Received user response for {self.user_id}: {response}")
        return f"User replied: {response}"

def handle_user_reply(user_id: int, text: str) -> bool:
    """
    Called by MasterBot when a message is received.
    Returns True if the message was handled as an answer to a tool, False otherwise.
    """
    if user_id in pending_interactions and pending_interactions[user_id].get("active"):
        interaction = pending_interactions[user_id]
        interaction["response"] = text
        interaction["active"] = False
        interaction["event"].set()
        return True
    return False

def get_pending_question(user_id: int) -> Optional[str]:
    """Checks if there's a question waiting to be sent to the user."""
    if user_id in pending_interactions and pending_interactions[user_id].get("active"):
        # We only return it once to avoid spamming
        if not pending_interactions[user_id].get("sent"):
            pending_interactions[user_id]["sent"] = True
            return pending_interactions[user_id]["question"]
    return None
