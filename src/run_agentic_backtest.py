"""Week 9 deliverable: Agentic (CrewAI + Ollama) backtest over a small
contiguous window of real BTCUSDT snapshots, compared against Baseline A
run over the identical window -- writes AGENTIC_METRICS.md.

Unlike Baseline A (pure Python, ran over all 40320 snapshots near-
instantly), each step here needs 5 sequential LLM calls (Data -> Feature
-> Regime -> Quote -> Risk), so this only covers a small contiguous
window (state -- inventory, cash -- must carry over step to step, so the
window can't be scattered samples like replay_sample.py used).
"""

import json
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from crewai import Crew, Process

from baseline import run_step as baseline_run_step
from baseline import simulate_fill
from crew import MarketMakingCrew, load_risk_inputs
from risk_validation import load_risk_limits

REPO_ROOT = Path(__file__).resolve().parent.parent
SNAPSHOT_FILE = (
    REPO_ROOT / "data" / "snapshots" / "BTCUSDT-1m-2026-06-05-2026-07-02.jsonl"
)
METRICS_FILE = REPO_ROOT / "AGENTIC_METRICS.md"

WINDOW_START = 10_000  # fixed offset -- reproducible, mid-dataset
WINDOW_SIZE = 30


def load_window() -> list[dict[str, Any]]:
    with open(SNAPSHOT_FILE, encoding="utf-8") as f:
        snapshots = [json.loads(line) for line in f]
    return snapshots[WINDOW_START : WINDOW_START + WINDOW_SIZE]


def run_agentic_step(
    market_making: MarketMakingCrew,
    snapshot: dict[str, Any],
    current_inventory: float,
    risk_inputs: dict[str, Any],
) -> tuple[dict[str, Any], str | None]:
    mini_crew = Crew(
        agents=[
            market_making.data_agent(),
            market_making.feature_agent(),
            market_making.regime_agent(),
            market_making.quote_agent(),
            market_making.risk_agent(),
        ],
        tasks=[
            market_making.data_ingestion_task(),
            market_making.feature_extraction_task(),
            market_making.regime_classification_task(),
            market_making.quoting_task(),
            market_making.risk_check_task(),
        ],
        process=Process.sequential,
        verbose=False,
    )
    inputs = {
        "snapshot": json.dumps(snapshot),
        "current_inventory": current_inventory,
        **risk_inputs,
    }
    result = mini_crew.kickoff(inputs=inputs)

    # risk_check_task has a guardrail, so result.raw is always valid JSON.
    risk_checked = json.loads(result.raw)

    # Best-effort: pull the regime label out of the regime_classification_task
    # output too, purely for reporting -- not required for the backtest math.
    regime_label = None
    try:
        regime_raw = result.tasks_output[2].raw
        start = regime_raw.find("{")
        end = regime_raw.rfind("}")
        regime_label = json.loads(regime_raw[start : end + 1]).get("regime")
    except Exception:
        regime_label = None

    return risk_checked, regime_label


def backtest(
    snapshots: list[dict[str, Any]],
    limits: dict[str, Any],
    decide,
) -> dict[str, Any]:
    """Shared backtest accounting loop. `decide(snapshot, current_inventory)`
    must return a risk-checked quote dict; fill mechanics are identical to
    Baseline A (same `simulate_fill`) so only the decision-making differs.
    """
    cash = 0.0
    inventory = 0.0
    equity_curve: list[float] = []
    inventory_history: list[float] = []
    risk_violations = 0
    kill_switches = 0
    filled_steps = 0
    extra_log: list[Any] = []

    for snap in snapshots:
        risk_checked, extra = decide(snap, inventory)
        extra_log.append(extra)

        if risk_checked["kill_switch"]:
            kill_switches += 1

        fills = simulate_fill(risk_checked, snap, inventory, limits)
        if risk_checked["risk_violation"] or fills["inventory_limited"]:
            risk_violations += 1

        filled_this_step = False
        if fills["bid_filled"]:
            cash -= risk_checked["bid_price"] * risk_checked["size"]
            inventory += risk_checked["size"]
            filled_this_step = True
        if fills["ask_filled"]:
            cash += risk_checked["ask_price"] * risk_checked["size"]
            inventory -= risk_checked["size"]
            filled_this_step = True
        if filled_this_step:
            filled_steps += 1

        equity_curve.append(cash + inventory * snap["last_price"])
        inventory_history.append(inventory)

    peak = float("-inf")
    max_drawdown = 0.0
    for equity in equity_curve:
        peak = max(peak, equity)
        max_drawdown = max(max_drawdown, peak - equity)

    n = len(snapshots)
    return {
        "n_snapshots": n,
        "net_pnl": equity_curve[-1] if equity_curve else 0.0,
        "max_drawdown": max_drawdown,
        "fill_ratio": filled_steps / n if n else 0.0,
        "mean_abs_inventory_deviation": (
            sum(abs(i) for i in inventory_history) / n if n else 0.0
        ),
        "risk_violations_count": risk_violations,
        "kill_switch_count": kill_switches,
        "final_inventory": inventory_history[-1] if inventory_history else 0.0,
        "extra_log": extra_log,
    }


def write_metrics(
    window: list[dict[str, Any]], baseline_res: dict[str, Any], agentic_res: dict[str, Any]
) -> None:
    def row(label: str, key: str, fmt: str = "{:.4f}") -> str:
        b, a = baseline_res[key], agentic_res[key]
        return f"| {label} | {fmt.format(b)} | {fmt.format(a)} |"

    lines = [
        "# Agentic vs Baseline Metrics (Week 9)",
        "",
        f"Same {len(window)}-snapshot contiguous window "
        f"({window[0]['timestamp']} to {window[-1]['timestamp']}), same "
        "risk.yaml limits and quote baseline, same fill mechanics -- only "
        "the regime/quote/risk decision-making differs: Baseline A uses "
        "fixed Python rules, Agentic B uses the full CrewAI + Ollama "
        "(llama3.2) 5-agent pipeline (Data->Feature->Regime->Quote->Risk).",
        "",
        "| Metric | Baseline A | Agentic B |",
        "|---|---|---|",
        row("Net PnL", "net_pnl", "{:.2f}"),
        row("Max Drawdown", "max_drawdown", "{:.2f}"),
        row("Fill Ratio", "fill_ratio"),
        row("Mean Abs Inventory Deviation (BTC)", "mean_abs_inventory_deviation", "{:.6f}"),
        f"| Risk Violations Count | {baseline_res['risk_violations_count']} | "
        f"{agentic_res['risk_violations_count']} |",
        f"| Kill-Switch Count | {baseline_res['kill_switch_count']} | "
        f"{agentic_res['kill_switch_count']} |",
        row("Final Inventory (BTC)", "final_inventory", "{:.6f}"),
        "",
        "## Agentic regime classifications over the window",
        "",
        "| step | timestamp | regime (LLM) |",
        "|---|---|---|",
    ]
    for i, (snap, regime) in enumerate(zip(window, agentic_res["extra_log"]), 1):
        lines.append(f"| {i} | {snap['timestamp']} | {regime or 'n/a (unparseable)'} |")

    lines.append("")
    lines.append(
        "This window is small (LLM latency -- 5 sequential Ollama calls per "
        "step) and its own metrics are not directly comparable in scale to "
        "BASELINE_METRICS.md's full 40320-snapshot run; the Baseline A "
        "column here is Baseline A re-run over this identical small window "
        "so the two are apples-to-apples."
    )

    METRICS_FILE.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {METRICS_FILE}")


def main() -> None:
    load_dotenv()
    limits = load_risk_limits()
    window = load_window()
    print(
        f"Window: {len(window)} snapshots, {window[0]['timestamp']} to "
        f"{window[-1]['timestamp']}"
    )

    print("Running Baseline A over the window...")

    def baseline_decide(snap, inv):
        step = baseline_run_step(snap, inv, limits)
        return step["risk_checked"], step["regime"]["regime"]

    baseline_res = backtest(window, limits, baseline_decide)

    print("Running Agentic B over the window (this will take a while)...")
    market_making = MarketMakingCrew()
    risk_inputs = load_risk_inputs()
    step_count = 0

    def agentic_decide(snap, inv):
        nonlocal step_count
        step_count += 1
        print(f"  [{step_count}/{len(window)}] {snap['timestamp']}")
        return run_agentic_step(market_making, snap, inv, risk_inputs)

    agentic_res = backtest(window, limits, agentic_decide)

    print("\nBaseline:", {k: v for k, v in baseline_res.items() if k != "extra_log"})
    print("Agentic:", {k: v for k, v in agentic_res.items() if k != "extra_log"})

    write_metrics(window, baseline_res, agentic_res)


if __name__ == "__main__":
    main()
