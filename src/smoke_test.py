import json

from dotenv import load_dotenv
from crewai import Crew, Process

from crew import MarketMakingCrew

MOCK_SNAPSHOT = {
    "timestamp": "2026-07-03T12:00:00Z",
    "bid": 60000.0,
    "ask": 60010.0,
    "last_price": 60005.0,
    "recent_trades": [
        {"price": 60002.0, "size": 0.01},
        {"price": 60006.0, "size": 0.02},
    ],
}


def main() -> None:
    """Exercise just the Data Agent against a mock snapshot, to confirm the
    CrewAI -> Ollama -> response path works before wiring real market data."""
    load_dotenv()
    market_making = MarketMakingCrew()

    data_only_crew = Crew(
        agents=[market_making.data_agent()],
        tasks=[market_making.data_ingestion_task()],
        process=Process.sequential,
        verbose=True,
    )
    result = data_only_crew.kickoff(inputs={"snapshot": json.dumps(MOCK_SNAPSHOT)})
    print(result)


if __name__ == "__main__":
    main()
