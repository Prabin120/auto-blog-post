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
    
    INTENTS = ["linkedin_post", "linkedin_direct_post", "blog_generation", "blog_upload", "status_check", "general_question", "unclear"]
    
    def __init__(self):
        pass  # Everything is handled via CrewAI/Agents

    
    def detect_intent(self, message: str, user_id: int, context: Optional[List[Dict]] = None) -> IntentResult:
        """
        Detect user intent using AI-powered classification with fallback to patterns.
        
        Args:
            message: User's message
            user_id: Telegram user ID for interactive tools
            context: List of previous messages
            
        Returns:
            IntentResult with detected intent and metadata
        """
        try:
            # Use simple LLM call for intent classification
            from crewai import LLM
            
            # Initialize LLM
            llm = LLM(
                model=os.getenv("MODEL", "openrouter/google/gemini-2.0-flash-exp:free"),
                api_key=os.getenv("OPENROUTER_API_KEY"),
                temperature=0.1  # Low temperature for consistent results
            )
            
            # Create prompt for intent classification
            prompt = f"""Classify the user intent and return ONLY JSON.

User message: "{message}"

Available intents:
- linkedin_post: User wants to create and post to LinkedIn
- linkedin_direct_post: User provides exact text to post on LinkedIn  
- blog_generation: User wants to generate a blog post
- blog_upload: User wants to upload pending blog posts
- status_check: User wants to check system status
- general_question: General conversation or question
- unclear: Intent is not clear

Return JSON format: {{"intent": "intent_name", "confidence": 0.9, "topic": "extracted_topic", "reasoning": "brief explanation"}}"""

            # Get AI response
            response = llm.call(prompt)
            
            # Parse JSON response
            try:
                # Clean up response
                json_str = response.strip()
                if "```json" in json_str:
                    json_str = json_str.split("```json")[1].split("```")[0].strip()
                elif "```" in json_str:
                    json_str = json_str.split("```")[1].split("```")[0].strip()
                
                # Find JSON object
                start = json_str.find('{')
                end = json_str.rfind('}')
                if start != -1 and end != -1:
                    json_str = json_str[start:end+1]
                
                result_data = json.loads(json_str)
                
                intent = result_data.get("intent", "unclear")
                confidence = float(result_data.get("confidence", 0.5))
                topic = result_data.get("topic")
                reasoning = result_data.get("reasoning")
                
                # Validate intent
                if intent not in self.INTENTS:
                    intent = "unclear"
                    confidence = 0.3
                
                logger.info(f"AI Intent: {intent} (conf: {confidence})")
                
                return IntentResult(
                    intent=intent,
                    confidence=confidence,
                    topic=topic,
                    reasoning=reasoning
                )
                
            except json.JSONDecodeError as e:
                logger.error(f"JSON parsing failed: {e}")
                return self._fallback_detection(message)
                
        except Exception as e:
            logger.error(f"AI intent detection failed: {e}")
            return self._fallback_detection(message)
    
    def generate_clarification(self, message: str, context: Optional[List[Dict]] = None) -> str:
        # Since the Orchestrator Agent is tasked with clarifying via the tool, 
        # this method might become redundant. However, we'll keep it as a backup 
        # for when the agent fails to use the tool but identifies 'unclear' intent.
        return ("I'm not exactly sure what you'd like me to do. \n\n"
               "Could you clarify if you want to post to LinkedIn, "
               "generate a blog post, or check the system status?")

    def _fallback_detection(self, message: str) -> IntentResult:
        """Simple keyword-based fallback with AI-like reasoning."""
        msg = message.lower()
        
        # Enhanced pattern matching with reasoning
        if any(phrase in msg for phrase in ["post this:", "share:", "linkedin post:", "just post"]):
            topic = self._extract_topic(message)
            return IntentResult("linkedin_direct_post", 0.9, topic, "Direct post pattern detected")
        
        if any(phrase in msg for phrase in ["linkedin", "post to linkedin"]):
            topic = self._extract_topic(message)
            return IntentResult("linkedin_post", 0.8, topic, "LinkedIn keyword detected")
        
        if any(phrase in msg for phrase in ["blog", "generate blog", "write blog", "create blog", "blog post"]):
            topic = self._extract_topic(message)
            return IntentResult("blog_generation", 0.8, topic, "Blog generation request")
        
        if any(phrase in msg for phrase in ["upload", "upload blogs", "upload pending", "post blogs", "publish blogs"]):
            return IntentResult("blog_upload", 0.9, None, "Blog upload request")
        
        if any(phrase in msg for phrase in ["status", "health", "scheduler", "running"]):
            return IntentResult("status_check", 0.8, None, "Status check request")
        
        # Default to general question
        return IntentResult("general_question", 0.4, message.strip(), "No specific intent detected")

    def _extract_topic(self, message: str) -> Optional[str]:
        """Extract topic from message using multiple patterns."""
        m = message.lower()
        
        # Pattern matching for topic extraction
        patterns = [
            "about ",
            "regarding ",
            "on ",
            "post ",
            "blog ",
            "generate ",
            "write ",
            "create "
        ]
        
        for pattern in patterns:
            if pattern in m:
                start_idx = m.find(pattern) + len(pattern)
                topic = message[start_idx:].strip()
                # Remove common prefixes
                for prefix in ["this:", "that:", "the ", "a "]:
                    if topic.lower().startswith(prefix):
                        topic = topic[len(prefix):].strip()
                return topic if topic else None
        
        # If no pattern matches, return the whole message as topic
        return message.strip()


# Singleton instance
_intent_detector = None

def get_intent_detector() -> AIIntentDetector:
    """Get or create the intent detector singleton."""
    global _intent_detector
    if _intent_detector is None:
        _intent_detector = AIIntentDetector()
    return _intent_detector
