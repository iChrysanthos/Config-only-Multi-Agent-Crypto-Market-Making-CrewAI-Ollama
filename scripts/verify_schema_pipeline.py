"""Verification for the response_format wiring in crew.py.
Runs the real 5-agent mini-crew (same shape as
run_agentic_backtest.py:run_agentic_step) over a handful of real snapshots
and prints each stage's raw output, so we can see the schemas hold up
end-to-end through actual CrewAI orchestration (not just direct LLM.call()
like scripts/smoke_response_format.py did). Does NOT write AGENTIC_METRICS.md
or touch the official backtest window.
"""

import json
import sys
from pathlib import Path

from dotenv import load_dotenv
from crewai import Crew, Process

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

from crew import MarketMakingCrew, load_risk_inputs  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
SNAPSHOT_FILE = REPO_ROOT / "data" / "snapshots" / "BTCUSDT-1m-2026-06-05-2026-07-02.jsonl"

N_STEPS = 3
START = 10_000  # same offset run_agentic_backtest.py uses


def main() -> None:
    with open(SNAPSHOT_FILE, encoding="utf-8") as f:
        snapshots = [json.loads(line) for line in f]
    window = snapshots[START : START + N_STEPS]

    mm = MarketMakingCrew()
    risk_inputs = load_risk_inputs()
    inventory = 0.0

    mini_crew = Crew(
        agents=[
            mm.data_agent(),
            mm.feature_agent(),
            mm.regime_agent(),
            mm.quote_agent(),
            mm.risk_agent(),
        ],
        tasks=[
            mm.data_ingestion_task(),
            mm.feature_extraction_task(),
            mm.regime_classification_task(),
            mm.quoting_task(),
            mm.risk_check_task(),
        ],
        process=Process.sequential,
        verbose=False,
    )

    for i, snap in enumerate(window, 1):
        print(f"\n{'=' * 70}\nSTEP {i}/{len(window)}  {snap['timestamp']}\n{'=' * 70}")
        inputs = {
            "snapshot": json.dumps(snap),
            "current_inventory": inventory,
            **risk_inputs,
        }
        result = mini_crew.kickoff(inputs=inputs)

        for stage_name, out in zip(
            ["data", "feature", "regime", "quote", "risk"], result.tasks_output
        ):
            raw = out.raw.strip()
            try:
                json.loads(raw)
                ok = "valid JSON"
            except json.JSONDecodeError:
                ok = "INVALID JSON"
            fence = " [markdown fence!]" if "```" in raw else ""
            print(f"  [{stage_name:8s}] {ok}{fence}: {raw}")

        risk_checked = json.loads(result.tasks_output[-1].raw)
        print(f"  -> risk_violation={risk_checked['risk_violation']} "
              f"kill_switch={risk_checked['kill_switch']}")


if __name__ == "__main__":
    main()
