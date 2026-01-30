from crewai import Agent, Crew, Process, Task, LLM
from crewai.project import CrewBase, agent, crew, task
from crewai.agents.agent_builder.base_agent import BaseAgent
from typing import List
from crewai_tools import SerperDevTool, ScrapeWebsiteTool
import dotenv, os
from pathlib import Path
from .models import BlogPost

# Load environment variables from the root .env file
# Root is 3 levels up from this file: src/blog_post_ai/crew.py
env_path = Path(__file__).resolve().parent.parent.parent / '.env'
dotenv.load_dotenv(dotenv_path=env_path)

if not os.getenv("SERPER_API_KEY"):
    # Fallback to checking in the current directory if the relative path failed
    dotenv.load_dotenv()

# OpenRouter Free Models - Verified Alternatives (Dec 2025)
# 1. deepseek/deepseek-r1:free - Strong reasoning, good for research.
# 2. meta-llama/llama-3.3-70b-instruct:free - High quality prose.
default_model = "openrouter/google/gemini-2.0-flash-exp:free"
model_name = os.getenv("MODEL", default_model)

# Distributing load:
# - Research & Styling: DeepSeek R1 (Reasoning focused)
# - Writing: Llama 3.3 70B (High quality prose)
research_llm = LLM(
    model=model_name,
    api_key=os.getenv("OPENROUTER_API_KEY"),
    temperature=0.7
)
writing_llm = LLM(
    model=model_name,
    api_key=os.getenv("OPENROUTER_API_KEY"),
    temperature=0.7
)
html_stylist_llm = LLM(
    model=model_name,
    api_key=os.getenv("OPENROUTER_API_KEY"),
    temperature=0.7
)

@CrewBase
class BlogPostAi():
    """BlogPostAi crew"""

    agents: List[BaseAgent]
    tasks: List[Task]

    @agent
    def researcher(self) -> Agent:
        return Agent(
            config=self.agents_config['researcher'], # type: ignore[index]
            verbose=True,
            llm=research_llm,
            tools=[SerperDevTool()]
        )

    @agent
    def writer(self) -> Agent:
        return Agent(
            config=self.agents_config['writer'], # type: ignore[index]
            verbose=True,
            llm=writing_llm
        )

    @agent
    def html_stylist(self) -> Agent:
        return Agent(
            config=self.agents_config['html_stylist'], # type: ignore[index]
            verbose=True,
            llm=html_stylist_llm # Using DeepSeek for styling
        )

    @agent
    def linkedin_manager(self) -> Agent:
        return Agent(
            config=self.agents_config['linkedin_manager'], # type: ignore[index]
            verbose=True,
            llm=writing_llm,
            tools=[ScrapeWebsiteTool()]
            # Tools added dynamically in handler with user_id
        )

    @agent
    def intent_orchestrator(self) -> Agent:
        return Agent(
            config=self.agents_config['intent_orchestrator'], # type: ignore[index]
            verbose=True,
            llm=research_llm,
            # Tools added dynamically in handler logic
        )

    @task
    def research_task(self) -> Task:
        return Task(
            config=self.tasks_config['research_task'], # type: ignore[index]
        )

    @task
    def writing_task(self) -> Task:
        return Task(
            config=self.tasks_config['writing_task'], # type: ignore[index]
        )

    @task
    def styling_task(self) -> Task:
        return Task(
            config=self.tasks_config['styling_task'], # type: ignore[index]
            output_file='blogs.json'
        )

    @task
    def linkedin_post_task(self) -> Task:
        return Task(
            config=self.tasks_config['linkedin_post_task'], # type: ignore[index]
        )

    @task
    def intent_classification_task(self) -> Task:
        return Task(
            config=self.tasks_config['intent_classification_task'], # type: ignore[index]
        )

    @crew
    def research_crew(self) -> Crew:
        """Creates the Research Crew (Step 1)"""
        return Crew(
            agents=[self.researcher()],
            tasks=[self.research_task()],
            process=Process.sequential,
            verbose=True,
            max_rpm=10
        )

    @crew
    def content_crew(self) -> Crew:
        """Creates the Content Crew (Step 2 - independent run per topic)"""
        return Crew(
            agents=[self.writer(), self.html_stylist()],
            tasks=[self.writing_task(), self.styling_task()],
            process=Process.sequential,
            verbose=True,
            max_rpm=10
        )

    @crew
    def linkedin_crew(self) -> Crew:
        """Creates the LinkedIn Posting Crew"""
        return Crew(
            agents=[self.linkedin_manager()],
            tasks=[self.linkedin_post_task()],
            process=Process.sequential,
            verbose=True
        )

    @crew
    def intent_crew(self) -> Crew:
        """Creates the Intent Orchestration Crew"""
        return Crew(
            agents=[self.intent_orchestrator()],
            tasks=[self.intent_classification_task()],
            process=Process.sequential,
            verbose=True
        )
