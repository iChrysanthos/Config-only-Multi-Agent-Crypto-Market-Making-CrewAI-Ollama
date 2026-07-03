import os

from crewai import Agent, Crew, LLM, Process, Task
from crewai.project import CrewBase, agent, crew, task


@CrewBase
class SmokeTestCrew:
    """Minimal crew that proves the CrewAI + Ollama stack is wired correctly."""

    agents_config = "config/agents.yaml"
    tasks_config = "config/tasks.yaml"

    def _ollama_llm(self) -> LLM:
        return LLM(
            model=f"ollama/{os.environ.get('OLLAMA_MODEL', 'llama3.1')}",
            base_url=os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434"),
        )

    @agent
    def smoke_tester(self) -> Agent:
        return Agent(
            config=self.agents_config["smoke_tester"],
            llm=self._ollama_llm(),
            verbose=True,
        )

    @task
    def smoke_test(self) -> Task:
        return Task(config=self.tasks_config["smoke_test"])

    @crew
    def crew(self) -> Crew:
        return Crew(
            agents=self.agents,
            tasks=self.tasks,
            process=Process.sequential,
            verbose=True,
        )
