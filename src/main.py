import json

from dotenv import load_dotenv

from crew import MarketMakingCrew, load_risk_inputs

MOCK_SNAPSHOT = {
    "timestamp": "2026-07-03T12:00:00Z",
    "bid": 60000.0,
    "ask": 60010.0,
    "last_price": 60005.0,
    "recent_trades": [
        {"price": 60002.0, "size": 0.01},
        {"price": 60006.0, "size": 0.02},
        {"price": 60004.0, "size": 0.015},
    ],
}


def main() -> None:
    load_dotenv()
    inputs = {
        "snapshot": json.dumps(MOCK_SNAPSHOT),
        "current_inventory": 0.0,
        **load_risk_inputs(),
    }
    result = MarketMakingCrew().crew().kickoff(inputs=inputs)
    print(result)


if __name__ == "__main__":
    main()
