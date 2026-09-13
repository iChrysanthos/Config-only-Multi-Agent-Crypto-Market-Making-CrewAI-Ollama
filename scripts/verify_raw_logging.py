"""Verification for open issue #3's guardrail-independent
metric. Confirms the raw-output capture + reference-quote
comparison mechanism works end-to-end through the REAL 5-agent mini-crew
(same shape as run_agentic_backtest.py) on a handful of real snapshots,
before wiring it into the actual official rerun script.

Does not touch crew.py/guardrails.py/risk_validation.py: the logging
wrapper sits entirely in this script, around the same guardrail callables
crew.py already uses -- Quote and Risk agents' Task objects are built here
directly (reusing MarketMakingCrew's config/agents), with a wrapping
guardrail substituted at construction time.
"""

import json
import sys
from pathlib import Path

from dotenv import load_dotenv
from crewai import Crew, Process, Task

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

from crew import MarketMakingCrew, load_risk_inputs  # noqa: E402
from guardrails import quoting_guardrail  # noqa: E402
from risk_validation import extract_json_object, load_risk_limits, risk_guardrail  # noqa: E402
from reference_quote import compare_to_reference, reference_quote  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
SNAPSHOT_FILE = REPO_ROOT / "data" / "snapshots" / "BTCUSDT-1m-2026-06-05-2026-07-02.jsonl"
START = 10_000
N_STEPS = 4


def make_logging_guardrail(real_guardrail, sink: dict, key: str):
    """Wrap a guardrail to also stash output.raw (the PRE-correction text)
    into sink[key] before delegating to the real guardrail unchanged."""

    def wrapped(output):
        sink[key] = output.raw
        return real_guardrail(output)

    return wrapped


def main() -> None:
    limits = load_risk_limits()
    with open(SNAPSHOT_FILE, encoding="utf-8") as f:
        snapshots = [json.loads(line) for line in f]
    window = snapshots[START : START + N_STEPS]

    mm = MarketMakingCrew()
    risk_inputs = load_risk_inputs()
    inventory = 0.0

    stage_results = {"quote": [], "risk": []}

    for i, snap in enumerate(window, 1):
        raw_sink: dict = {}
        # Rebuild Quote/Risk tasks per step with logging-wrapped guardrails;
        # Data/Feature/Regime use the normal (already-correct) methods.
        quoting_task_logged = Task(
            config=mm.tasks_config["quoting_task"],
            guardrail=make_logging_guardrail(quoting_guardrail, raw_sink, "quote"),
        )
        risk_task_logged = Task(
            config=mm.tasks_config["risk_check_task"],
            guardrail=make_logging_guardrail(risk_guardrail, raw_sink, "risk"),
        )

        mini_crew = Crew(
            agents=[
                mm.data_agent(), mm.feature_agent(), mm.regime_agent(),
                mm.quote_agent(), mm.risk_agent(),
            ],
            tasks=[
                mm.data_ingestion_task(), mm.feature_extraction_task(),
                mm.regime_classification_task(), quoting_task_logged, risk_task_logged,
            ],
            process=Process.sequential,
            verbose=False,
        )
        inputs = {"snapshot": json.dumps(snap), "current_inventory": inventory, **risk_inputs}
        mini_crew.kickoff(inputs=inputs)

        ref = reference_quote(snap, limits)
        print(f"\n--- step {i}/{len(window)} {snap['timestamp']} ---")
        print(f"  reference: mid={ref['mid']:.2f} spread_bps={ref['spread_bps']:.2f} size={ref['size']:.6f}")

        for stage in ("quote", "risk"):
            raw = raw_sink.get(stage, "")
            cmp = compare_to_reference(raw, ref, extract_json_object)
            stage_results[stage].append(cmp)
            print(f"  [{stage:5s}] raw={raw!r}")
            print(f"           valid_json={cmp['valid_json']} "
                  f"mid_dev_bps={cmp['mid_dev_bps']} "
                  f"spread_err_bps={cmp['spread_err_bps']} "
                  f"size_err={cmp['size_err']}")

        # reference_quote() doesn't depend on inventory (baseline.py's static
        # rule doesn't take it as input), so inventory is left flat at 0.0
        # for this mechanism check -- the official rerun script carries it
        # over properly, same as run_agentic_backtest.py already does.

    print("\n" + "=" * 70)
    print("AGGREGATES (this tiny 4-step sample only -- not the official rerun)")
    print("=" * 70)
    for stage, results in stage_results.items():
        n = len(results)
        n_valid = sum(r["valid_json"] for r in results)
        valid_pct = n_valid / n * 100 if n else 0.0
        mid_devs = [r["mid_dev_bps"] for r in results if r["mid_dev_bps"] is not None]
        spread_errs = [r["spread_err_bps"] for r in results if r["spread_err_bps"] is not None]
        size_errs = [r["size_err"] for r in results if r["size_err"] is not None]
        print(f"[{stage}] valid JSON: {n_valid}/{n} ({valid_pct:.0f}%)")
        if mid_devs:
            print(f"         mean |mid dev| bps: {sum(abs(v) for v in mid_devs) / len(mid_devs):.2f}")
        if spread_errs:
            print(f"         mean |spread err| bps: {sum(abs(v) for v in spread_errs) / len(spread_errs):.2f}")
        if size_errs:
            print(f"         mean |size err|: {sum(abs(v) for v in size_errs) / len(size_errs):.6f}")


if __name__ == "__main__":
    main()
