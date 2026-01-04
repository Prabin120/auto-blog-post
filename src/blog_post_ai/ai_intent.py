import os
import json
import logging
from typing import Dict, List, Optional, Tuple
from crewai import LLM

logger = logging.getLogger(__name__)

# Initialize LLM for intent detection
class IntentResult:
    """Result of intent detection."""
    def __init__(self, intent: str, confidence: float, topic: Optional[str] = None, 
                 reasoning: Optional[str] = None, parameters: Optional[Dict] = None):
        self.intent = intent
        self.confidence = confidence
        self.topic = topic
        self.reasoning = reasoning
        self.parameters = parameters or {}

class AIIntentDetector:
    """AI-powered intent detection using an Orchestrator Agent."""
    
    INTENTS = ["linkedin_post", "linkedin_direct_post", "blog_generation", "status_check", "general_question", "unclear"]
    
    def __init__(self):
        pass  # Everything is handled via CrewAI/Agents

    
    def detect_intent(self, message: str, user_id: int, context: Optional[List[Dict]] = None) -> IntentResult:
        """
        Detect user intent using the Intent Orchestrator Agent.
        
        Args:
            message: User's message
            user_id: Telegram user ID for interactive tools
            context: List of previous messages
            
        Returns:
            IntentResult with detected intent and metadata
        """
        # Format context
        context_str = "None"
        if context:
            context_str = "\n".join([
                f"{msg['role']}: {msg['content']}" 
                for msg in context[-3:]
            ])
        
        try:
            from .crew import BlogPostAi
            from .tools.telegram_tool import AskUserTool
            
            # Initialize crew
            crew_instance = BlogPostAi()
            
            # Get the orchestrator agent and set its tool with user_id
            orchestrator = crew_instance.intent_orchestrator()
            orchestrator.tools = [AskUserTool(user_id=user_id)]
            
            # Create local crew
            local_crew = crew_instance.intent_crew()
            local_crew.agents = [orchestrator]
            
            # Run the agentic classification
            # Note: In the master bot, this should ideally be run in an executor
            # but we'll assume the caller handles the async part or we'll wrap it.
            result = local_crew.kickoff(inputs={
                "message": message,
                "context": context_str
            })
            
            response_text = str(result)
            
            # Try to parse JSON from the agent's output
            # Agents sometimes wrap JSON in markdown or add commentary
            json_str = response_text.strip()
            if "```json" in json_str:
                json_str = json_str.split("```json")[1].split("```")[0].strip()
            elif "```" in json_str:
                json_str = json_str.split("```")[1].split("```")[0].strip()
            
            # Find the first { and last } if it's still messy
            start = json_str.find('{')
            end = json_str.rfind('}')
            if start != -1 and end != -1:
                json_str = json_str[start:end+1]

            result_data = json.loads(json_str)
            
            intent = result_data.get("intent", "unclear")
            confidence = float(result_data.get("confidence", 0.5))
            topic = result_data.get("topic")
            reasoning = result_data.get("reasoning")
            
            logger.info(f"Agentic Intent: {intent} (conf: {confidence})")
            
            return IntentResult(
                intent=intent,
                confidence=confidence,
                topic=topic,
                reasoning=reasoning
            )
            
        except Exception as e:
            logger.error(f"Agentic intent detection failed: {e}")
            return self._fallback_detection(message)
    
    def generate_clarification(self, message: str, context: Optional[List[Dict]] = None) -> str:
        # Since the Orchestrator Agent is tasked with clarifying via the tool, 
        # this method might become redundant. However, we'll keep it as a backup 
        # for when the agent fails to use the tool but identifies 'unclear' intent.
        return ("I'm not exactly sure what you'd like me to do. \n\n"
               "Could you clarify if you want to post to LinkedIn, "
               "generate a blog post, or check the system status?")

    def _fallback_detection(self, message: str) -> IntentResult:
        """Simple keyword-based fallback if agent fails."""
        msg = message.lower()
        if any(w in msg for w in ["linkedin", "post to linkedin"]):
            return IntentResult("linkedin_post", 0.6, self._extract_topic(message))
        if any(w in msg for w in ["blog", "write blog", "crew"]):
            return IntentResult("blog_generation", 0.6, self._extract_topic(message))
        if any(w in msg for w in ["status", "health", "scheduler"]):
            return IntentResult("status_check", 0.6)
        return IntentResult("unclear", 0.3)

    def _extract_topic(self, message: str) -> Optional[str]:
        """Rudimentary topic extraction."""
        m = message.lower()
        for p in ["about ", "post ", "blog "]:
            if p in m:
                return message[m.find(p)+len(p):].strip()
        return message.strip()


# Singleton instance
_intent_detector = None

def get_intent_detector() -> AIIntentDetector:
    """Get or create the intent detector singleton."""
    global _intent_detector
    if _intent_detector is None:
        _intent_detector = AIIntentDetector()
    return _intent_detector
