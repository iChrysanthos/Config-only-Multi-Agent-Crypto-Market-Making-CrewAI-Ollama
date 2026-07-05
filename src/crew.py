import os
from pathlib import Path
from typing import Any

import yaml
from crewai import Agent, Crew, LLM, Process, Task
from crewai.project import CrewBase, agent, crew, llm, task

from guardrails import (
    data_ingestion_guardrail,
    feature_extraction_guardrail,
    quoting_guardrail,
    regime_classification_guardrail,
)
from risk_validation import risk_guardrail

CONFIG_DIR = Path(__file__).resolve().parent / "config"


def load_risk_inputs() -> dict[str, Any]:
    """Flatten config/risk.yaml into the {var} keys used by tasks.yaml."""
    with open(CONFIG_DIR / "risk.yaml", encoding="utf-8") as f:
        risk = yaml.safe_load(f)
    return {
        "risk_max_abs_position": risk["inventory"]["max_abs_position"],
        "risk_inventory_units": risk["inventory"]["units"],
        "risk_min_spread_bps": risk["spread"]["min_bps"],
        "risk_max_spread_bps": risk["spread"]["max_bps"],
        "risk_max_size_mult": risk["size"]["max_mult"],
        "risk_default_size_mult": risk["defaults"]["size_mult"],
        "base_half_spread_bps": risk["quote_baseline"]["base_half_spread_bps"],
        "base_size": risk["quote_baseline"]["base_size"],
    }


@CrewBase
class MarketMakingCrew:
    """Config-only paper market-making pipeline: CrewAI agents/tasks defined
    in YAML, running locally against Ollama."""

    agents_config = "config/agents.yaml"
    tasks_config = "config/tasks.yaml"

    @llm
    def ollama_llm(self) -> LLM:
        return LLM(
            model=f"ollama/{os.environ.get('OLLAMA_MODEL', 'llama3.2')}",
            base_url=os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434"),
            # Lower than Ollama's default (~0.7-0.8) -- these tasks are
            # numeric/structured, not creative, so less sampling
            # randomness should mean more consistent arithmetic and
            # fewer malformed-JSON outputs (see DATA_NOTES.md).
            temperature=0.2,
        )

    @agent
    def data_agent(self) -> Agent:
        return Agent(config=self.agents_config["data_agent"])

    @agent
    def feature_agent(self) -> Agent:
        return Agent(config=self.agents_config["feature_agent"])

    @agent
    def regime_agent(self) -> Agent:
        return Agent(config=self.agents_config["regime_agent"])

    @agent
    def quote_agent(self) -> Agent:
        return Agent(config=self.agents_config["quote_agent"])

    @agent
    def risk_agent(self) -> Agent:
        return Agent(config=self.agents_config["risk_agent"])

    @agent
    def simulation_agent(self) -> Agent:
        return Agent(config=self.agents_config["simulation_agent"])

    @agent
    def report_agent(self) -> Agent:
        return Agent(config=self.agents_config["report_agent"])

    @task
    def data_ingestion_task(self) -> Task:
        return Task(
            config=self.tasks_config["data_ingestion_task"],
            guardrail=data_ingestion_guardrail,
        )

    @task
    def feature_extraction_task(self) -> Task:
        return Task(
            config=self.tasks_config["feature_extraction_task"],
            guardrail=feature_extraction_guardrail,
        )

    @task
    def regime_classification_task(self) -> Task:
        return Task(
            config=self.tasks_config["regime_classification_task"],
            guardrail=regime_classification_guardrail,
        )

    @task
    def quoting_task(self) -> Task:
        return Task(
            config=self.tasks_config["quoting_task"], guardrail=quoting_guardrail
        )

    @task
    def risk_check_task(self) -> Task:
        return Task(
            config=self.tasks_config["risk_check_task"], guardrail=risk_guardrail
        )

    @task
    def simulation_task(self) -> Task:
        return Task(config=self.tasks_config["simulation_task"])

    @task
    def report_task(self) -> Task:
        return Task(config=self.tasks_config["report_task"])

    @crew
    def crew(self) -> Crew:
        return Crew(
            agents=self.agents,
            tasks=self.tasks,
            process=Process.sequential,
            verbose=True,
        )
