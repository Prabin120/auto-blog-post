from crewai import Agent, Crew, Process, Task, LLM
from crewai.project import CrewBase, agent, crew, task
from crewai.agents.agent_builder.base_agent import BaseAgent
from typing import List
from crewai_tools import SerperDevTool
import dotenv, os
from pathlib import Path
from blog_post_ai.models import BlogPost

# Load environment variables from the root .env file
env_path = Path(__file__).resolve().parent.parent.parent.parent / '.env'
dotenv.load_dotenv(dotenv_path=env_path)

if not os.getenv("SERPER_API_KEY"):
    # Fallback to checking in the current directory if the relative path failed
    dotenv.load_dotenv()

# OpenRouter Free Models - Verified Alternatives (Dec 2025)
# 1. deepseek/deepseek-r1:free - Strong reasoning, good for research.
# 2. meta-llama/llama-3.3-70b-instruct:free - High quality prose.
deepseek_model = "openrouter/tngtech/deepseek-r1t2-chimera:free"
llama_model = "openrouter/meta-llama/llama-3.3-70b-instruct:free"
mimo_v2_flash_model = "openrouter/xiaomi/mimo-v2-flash:free"

# Distributing load:
# - Research & Styling: DeepSeek R1 (Reasoning focused)
# - Writing: Llama 3.3 70B (High quality prose)
research_llm = LLM(
    model=mimo_v2_flash_model,
    api_key=os.getenv("OPENROUTER_API_KEY"),
    temperature=0.7
)
writing_llm = LLM(
    model=mimo_v2_flash_model,
    api_key=os.getenv("OPENROUTER_API_KEY"),
    temperature=0.7
)
html_stylist_llm = LLM(
    model=mimo_v2_flash_model,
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
            output_pydantic=BlogPost,
            output_file='blogs.json'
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
