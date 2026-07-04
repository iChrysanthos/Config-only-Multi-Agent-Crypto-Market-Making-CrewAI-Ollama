"""Week 8 deliverable: Baseline A (static rules) backtest over the full
committed BTCUSDT dataset, producing the brief's required metrics
(Net PnL, Max Drawdown, Fill Ratio, Mean Absolute Inventory Deviation,
Risk Violations Count) -- writes BASELINE_METRICS.md.
"""

import json
from pathlib import Path
from typing import Any

from baseline import run_step
from risk_validation import load_risk_limits

REPO_ROOT = Path(__file__).resolve().parent.parent
SNAPSHOT_FILE = (
    REPO_ROOT / "data" / "snapshots" / "BTCUSDT-1m-2026-06-05-2026-07-02.jsonl"
)
METRICS_FILE = REPO_ROOT / "BASELINE_METRICS.md"


def load_snapshots() -> list[dict[str, Any]]:
    with open(SNAPSHOT_FILE, encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def backtest(snapshots: list[dict[str, Any]], limits: dict[str, Any]) -> dict[str, Any]:
    cash = 0.0
    inventory = 0.0
    equity_curve: list[float] = []
    inventory_history: list[float] = []
    risk_violations = 0
    kill_switches = 0
    filled_steps = 0

    for snap in snapshots:
        step = run_step(snap, inventory, limits)
        rc = step["risk_checked"]
        fills = step["fills"]

        if rc["risk_violation"] or fills["inventory_limited"]:
            risk_violations += 1
        if rc["kill_switch"]:
            kill_switches += 1

        filled_this_step = False
        if fills["bid_filled"]:
            cash -= rc["bid_price"] * rc["size"]
            inventory += rc["size"]
            filled_this_step = True
        if fills["ask_filled"]:
            cash += rc["ask_price"] * rc["size"]
            inventory -= rc["size"]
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
    }


def write_metrics(results: dict[str, Any]) -> None:
    lines = [
        "# Baseline A Metrics (static rules, Week 8)",
        "",
        "Deterministic rule-based market maker (no LLM) run over the full "
        f"committed BTCUSDT dataset ({results['n_snapshots']} 1-minute "
        "snapshots, 2026-06-05 to 2026-07-02). Same risk.yaml limits and "
        "quote baseline as the agentic pipeline -- only the regime/quote "
        "decision logic differs (fixed rule vs LLM).",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| Net PnL | {results['net_pnl']:.2f} |",
        f"| Max Drawdown | {results['max_drawdown']:.2f} |",
        f"| Fill Ratio | {results['fill_ratio']:.4f} |",
        f"| Mean Absolute Inventory Deviation | {results['mean_abs_inventory_deviation']:.6f} BTC |",
        f"| Risk Violations Count | {results['risk_violations_count']} |",
        f"| Kill-Switch Count | {results['kill_switch_count']} |",
        f"| Final Inventory | {results['final_inventory']:.6f} BTC |",
        "",
        "## Rule used",
        "",
        "- Regime: \"volatile\" if short-term volatility (stdev of "
        "recent_trades prices) exceeds 20 bps of mid, else \"normal\".",
        "- Volatile: spread_mult x1.5, size_mult x0.5 of the config "
        "defaults; Normal: config defaults unchanged.",
        "- Quote: base_half_spread_bps/base_size from risk.yaml, scaled by "
        "the regime multipliers.",
        "- Risk check: same `risk_validation.clamp_quote` used by the "
        "agentic pipeline's guardrail (spread/size limits).",
        "- Fill: passive/resting-order assumption -- filled at our own "
        "quote price if any of the snapshot's recent_trades traded at or "
        "through it, subject to the inventory position limit gating each "
        "side of the fill independently (so the maker can always trade "
        "back toward flat even at the limit).",
        "",
        "This is intentionally simple and untuned: its purpose is to be a "
        "fixed, unintelligent comparison point for the agentic (CrewAI + "
        "Ollama) pipeline, not a competitive strategy in its own right.",
    ]
    METRICS_FILE.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {METRICS_FILE}")


def main() -> None:
    limits = load_risk_limits()
    snapshots = load_snapshots()
    print(f"Backtesting {len(snapshots)} snapshots (Baseline A, static rules)...")
    results = backtest(snapshots, limits)
    for key, value in results.items():
        print(f"  {key}: {value}")
    write_metrics(results)


if __name__ == "__main__":
    main()
