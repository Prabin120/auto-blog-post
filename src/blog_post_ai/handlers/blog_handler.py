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
        try:
            await update.message.reply_text(
                f"Starting blog generation for: {topic}\n\n"
                "This will take a few minutes as I coordinate my research and writing agents. "
                "I'll notify you once it's ready!"
            )
        except Exception as e:
            logger.error(f"Failed to send initial message: {e}")
            # Continue even if initial message fails
        
        # Run the crew in a separate thread to avoid blocking the bot
        try:
            import asyncio
            from ..crew import BlogPostAi
            
            # Create a custom run function that uses the specific topic
            def run_blog_generation():
                try:
                    # Use the current date and custom topic
                    from datetime import datetime
                    current_date = str(datetime.now().date())
                    
                    inputs_research = {
                        'main_topic': topic,
                        'current_date': current_date
                    }
                    
                    # Run research crew
                    research_output = BlogPostAi().research_crew().kickoff(inputs=inputs_research)
                    
                    # Parse research output
                    import ast
                    try:
                        cleaned_output = str(research_output).strip()
                        if "```" in cleaned_output:
                            cleaned_output = cleaned_output.split("```")[1].strip()
                            if cleaned_output.startswith("python") or cleaned_output.startswith("json"):
                                cleaned_output = cleaned_output[6:].strip() if cleaned_output.startswith("python") else cleaned_output[4:].strip()
                        
                        topics = ast.literal_eval(cleaned_output)
                        if not isinstance(topics, list):
                            topics = [cleaned_output]
                    except Exception as e:
                        topics = [str(research_output)]
                    
                    # Generate content for each topic
                    from pathlib import Path
                    output_dir = Path("blog-posts")
                    output_dir.mkdir(exist_ok=True)
                    
                    for index, sub_topic in enumerate(topics):
                        inputs_content = {
                            'sub_topic': sub_topic,
                            'context': f"Part of a series on {topic}. Latest research from {current_date}.",
                            'current_date': current_date
                        }
                        
                        result = BlogPostAi().content_crew().kickoff(inputs=inputs_content)
                        
                        # Save the result
                        slug = sub_topic.lower().replace(" ", "-").replace("/", "").replace(":", "")[:50]
                        filename = output_dir / f"{slug}.json"
                        
                        final_data = result.pydantic if hasattr(result, 'pydantic') and result.pydantic else result
                        
                        if hasattr(final_data, 'raw'): 
                            final_data = final_data.raw

                        if hasattr(final_data, 'model_dump_json'):
                            json_str = final_data.model_dump_json(indent=2)
                            with open(filename, 'w', encoding='utf-8') as f:
                                f.write(json_str)
                        elif hasattr(final_data, 'json'):
                            json_str = final_data.json(indent=2)
                            with open(filename, 'w', encoding='utf-8') as f:
                                f.write(json_str)
                        else:
                            raw_output = str(final_data)
                            if "```json" in raw_output:
                                raw_output = raw_output.split("```json")[1]
                            if "```" in raw_output:
                                raw_output = raw_output.split("```")[0]
                            
                            raw_output = raw_output.strip()
                            
                            try:
                                import json
                                json_data = json.loads(raw_output)
                                with open(filename, 'w', encoding='utf-8') as f:
                                    json.dump(json_data, f, indent=2, ensure_ascii=False)
                            except:
                                with open(filename, 'w', encoding='utf-8') as f:
                                    f.write(raw_output)
                    
                    # Send completion notification
                    try:
                        from ..notifications import send_telegram_message
                        message = f"Blog Generation Complete!\n\nGenerated {len(topics)} blog posts about '{topic}'.\n\nCheck the 'blog-posts' folder for the results."
                        send_telegram_message(message)
                    except Exception as e:
                        logger.error(f"Failed to send completion notification: {e}")
                    
                except Exception as e:
                    logger.error(f"Blog generation failed: {e}")
                    try:
                        from ..notifications import send_telegram_message
                        message = f"Blog Generation Failed\n\nError: {str(e)}"
                        send_telegram_message(message)
                    except Exception as e2:
                        logger.error(f"Failed to send error notification: {e2}")
            
            # Run in background thread
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, run_blog_generation)
            
        except Exception as e:
            logger.error(f"Failed to start blog crew: {e}")
            try:
                await update.message.reply_text("❌ Failed to start the blog generation process.")
            except Exception as e2:
                logger.error(f"Failed to send error message: {e2}")
