#!/usr/bin/env python
import sys
import warnings
from datetime import datetime
from pathlib import Path
from .crew import BlogPostAi
from .linkedin_manager import LinkedInManager
from .master_bot import run_master_bot
import os
import json
from dotenv import load_dotenv

load_dotenv()

warnings.filterwarnings("ignore", category=SyntaxWarning, module="pysbd")

def run():
    """
    Run the crew.
    """
    print("## AI Blog Post Generator (Autonomous Mode) ##")
    
    current_date = str(datetime.now().date())
    main_topic = f"Top AI Trends and Tools {current_date}"
    
    inputs_research = {
        'main_topic': main_topic,
        'current_date': current_date
    }

    try:
        # Step 1: Research Phase
        print(f"Starting Research on: {main_topic}...")
        research_output = BlogPostAi().research_crew().kickoff(inputs=inputs_research)
        
        # Parse the research output (EXPECTED: A string representation of a list)
        import ast
        try:
            # Clean up the string to ensure it's a valid list representation
            cleaned_output = str(research_output).strip()
            # Sometimes LLMs wrap in markdown code blocks
            if "```" in cleaned_output:
                cleaned_output = cleaned_output.split("```")[1].strip()
                if cleaned_output.startswith("python") or cleaned_output.startswith("json"):
                     cleaned_output = cleaned_output[6:].strip() if cleaned_output.startswith("python") else cleaned_output[4:].strip()
            
            topics = ast.literal_eval(cleaned_output)
            if not isinstance(topics, list):
                # Fallback if evaluation didn't return a list
                topics = [cleaned_output]
        except Exception as e:
            print(f"Warning: Could not parse research output list ({e}). Treating as single topic.")
            topics = [str(research_output)]

        print(f"\nIdentified Topics: {topics}\n")

        # Step 2: Content Generation Loop
        output_dir = Path("blog-posts")
        output_dir.mkdir(exist_ok=True)
        
        for index, sub_topic in enumerate(topics):
            print(f"generating post {index + 1}/{len(topics)}: {sub_topic}...")
            
            inputs_content = {
                'sub_topic': sub_topic,
                'context': f"Part of a series on {main_topic}. Latest research from {current_date}.",
                'current_date': current_date
            }
            
            # Run the content crew for this specific topic
            result = BlogPostAi().content_crew().kickoff(inputs=inputs_content)
            
            # Save the result
            slug = sub_topic.lower().replace(" ", "-").replace("/", "").replace(":", "")[:50]
            filename = output_dir / f"{slug}.json"
            
            # Robust JSON parsing
            raw_output = result.raw if hasattr(result, 'raw') else str(result)
            
            def robust_json_parse(text):
                import json
                import re
                
                # 1. Remove markdown code fences
                text = re.sub(r'^```(?:json)?\s*', '', text, flags=re.MULTILINE)
                text = re.sub(r'\s*```$', '', text, flags=re.MULTILINE)
                text = text.strip()
                
                try:
                    return json.loads(text)
                except json.JSONDecodeError:
                    # 2. Try to fix unescaped newlines within strings
                    # This is common in LLM-generated JSON
                    try:
                        # Find all string values and escape their newlines
                        # A bit risky but often works for simple JSON
                        fixed_text = re.sub(r'(": ")(.*?)("[,}\n])', 
                                           lambda m: m.group(1) + m.group(2).replace('\n', '\\n').replace('\r', '\\r') + m.group(3), 
                                           text, flags=re.DOTALL)
                        return json.loads(fixed_text)
                    except:
                        # 3. Last ditch: try to extract anything between { and }
                        match = re.search(r'(\{.*\})', text, re.DOTALL)
                        if match:
                            try:
                                return json.loads(match.group(1))
                            except:
                                pass
                return None

            json_data = robust_json_parse(raw_output)
            
            if json_data:
                # 1. Force status to published
                json_data['status'] = 'published'
                
                with open(filename, 'w', encoding='utf-8') as f:
                    json.dump(json_data, f, indent=2, ensure_ascii=False)
                print(f"Saved: {filename}")

                # 2. LinkedIn Automation
                try:
                    blog_slug = json_data.get('slug', '')
                    blog_url = f"https://apticode.in/blogs/{blog_slug}"
                    blog_title = json_data.get('title', sub_topic)
                    
                    print(f"Drafting LinkedIn post for: {blog_title}...")
                    
                    # Generate the post content
                    li_inputs = {
                        "topic": f"{blog_title}",
                        "context": f"Summary: {str(json_data.get('content', ''))[:300]}...\n\nRead full article at: {blog_url}\n\nNOTE: Ensure the generated post typically encourages clicking the link."
                    }
                    
                    li_result = BlogPostAi().linkedin_crew().kickoff(inputs=li_inputs)
                    li_draft = str(li_result)
                    
                    print(f"LinkedIn Draft Generated:\n{li_draft[:100]}...")

                    # 3. Publish to LinkedIn
                    token = os.getenv("LINKEDIN_ACCESS_TOKEN")
                    sub = os.getenv("LINKEDIN_USER_SUB")
                    
                    print(f"Checking LinkedIn credentials (Token: {'set' if token else 'missing'}, Sub: {'set' if sub else 'missing'})...")
                    
                    if token and sub:
                        print("Publishing to LinkedIn...")
                        manager = LinkedInManager()
                        post_url = manager.create_post(li_draft, token, sub)
                        if post_url:
                            print(f"✅ Successfully posted to LinkedIn: {post_url}")
                        else:
                            print("❌ Failed to publish to LinkedIn (check logs).")
                    else:
                        print("⚠️ Skipping LinkedIn publish: Missing LINKEDIN_ACCESS_TOKEN or LINKEDIN_USER_SUB.")
                        
                except Exception as e:
                    print(f"❌ Error in LinkedIn automation: {e}")

            else:
                print(f"Error: Could not parse JSON for {sub_topic}. Saving raw output.")
                with open(filename.with_suffix('.txt'), 'w', encoding='utf-8') as f:
                    f.write(raw_output)

        print("\n\n########################")
        print("## ALL BLOG POSTS GENERATED ##")
        print("########################\n")
        print(f"Check the 'blog-posts' folder.")
        
    except Exception as e:
        raise Exception(f"An error occurred while running the crew: {e}")

def train():
    """
    Train the crew for a given number of iterations.
    """
    inputs = {
        "topic": "AI LLMs",
        'current_year': str(datetime.now().year),
        'current_date': str(datetime.now().date())
    }
    try:
        BlogPostAi().crew().train(n_iterations=int(sys.argv[1]), filename=sys.argv[2], inputs=inputs)
    except Exception as e:
        raise Exception(f"An error occurred while training the crew: {e}")

def replay():
    """
    Replay the crew execution from a specific task.
    """
    try:
        BlogPostAi().crew().replay(task_id=sys.argv[1])
    except Exception as e:
        raise Exception(f"An error occurred while replaying the crew: {e}")

def test():
    """
    Test the crew execution and returns the results.
    """
    inputs = {
        "topic": "AI LLMs",
        "current_year": str(datetime.now().year),
        "current_date": str(datetime.now().date())
    }
    try:
        BlogPostAi().crew().test(n_iterations=int(sys.argv[1]), eval_llm=sys.argv[2], inputs=inputs)
    except Exception as e:
        raise Exception(f"An error occurred while testing the crew: {e}")

if __name__ == "__main__":
    # Check for command line arguments
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == "bot":
            # Run Master Bot mode
            print("🤖 Starting Master SEO Bot...")
            run_master_bot()
        elif command == "train":
            train()
        elif command == "replay":
            replay()
        elif command == "test":
            test()
        else:
            print(f"Unknown command: {command}")
            print("Available commands: bot, train, replay, test")
            print("Run without arguments for blog generation mode")
    else:
        # Default: Run blog generation
        run()

