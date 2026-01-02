#!/usr/bin/env python
import sys
import warnings
from datetime import datetime
from pathlib import Path
from .crew import BlogPostAi
from .master_bot import run_master_bot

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
            # We use a fresh instance to ensure clean state if needed, though CrewAI handles this usually.
            result = BlogPostAi().content_crew().kickoff(inputs=inputs_content)
            
            # Save the result
            slug = sub_topic.lower().replace(" ", "-").replace("/", "").replace(":", "")[:50]
            filename = output_dir / f"{slug}.json"
            
            # The result from CrewAI with output_pydantic is typically the Pydantic object itself
            # or a CrewOutput object where the output is the Pydantic object.
            
            # CrewAI 0.x/1.x behavior: result is CrewOutput. result.pydantic or result.raw might hold it.
            # If it's the direct object:
            
            final_data = result.pydantic if hasattr(result, 'pydantic') and result.pydantic else result
            
            # If it's still a CrewOutput but pydantic wasn't set (unlikely with output_pydantic), check raw
            if hasattr(final_data, 'raw'): 
                final_data = final_data.raw

            # If we got the Pydantic model, we can dump it directly
            if hasattr(final_data, 'model_dump_json'):
                json_str = final_data.model_dump_json(indent=2)
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(json_str)
            elif hasattr(final_data, 'json'): # Pydantic v1
                json_str = final_data.json(indent=2)
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(json_str)
            else:
                 # Fallback to previous string parsing if something went wrong and we got a string
                 raw_output = str(final_data)
                 # Remove markdown logic if present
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
            
            print(f"Saved: {filename}")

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

