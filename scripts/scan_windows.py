"""Analysis for open issue #2 (unfair baseline comparison).
Scans the full committed dataset for 30-snapshot windows
where Baseline A actually trades (non-zero fills), by literally running the
real backtest.run_step()/simulate_fill() over every candidate window rather
than guessing from a volatility proxy. Read-only: does not touch
BASELINE_METRICS.md / AGENTIC_METRICS.md or any run_logs/.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from baseline import run_step  # noqa: E402
from risk_validation import load_risk_limits  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
SNAPSHOT_FILE = REPO_ROOT / "data" / "snapshots" / "BTCUSDT-1m-2026-06-05-2026-07-02.jsonl"

WINDOW_SIZE = 30          # same size as the original matched-window comparison
STRIDE = 15               # half-window stride -- dense enough, still fast
ORIGINAL_WINDOW_START_TS = "2026-06-11T22:40:00+00:00"  # exclude/flag, already used


def run_window(snapshots, limits):
    """Same accounting shape as run_baseline.py, but fill-focused."""
    inventory = 0.0
    filled_steps = 0
    total_fills = 0
    risk_violations = 0
    kill_switches = 0
    spread_bps_values = []

    for snap in snapshots:
        step = run_step(snap, inventory, limits)
        rc = step["risk_checked"]
        fills = step["fills"]
        spread_bps_values.append(step["features"]["spread_bps"])

        if rc["risk_violation"] or fills["inventory_limited"]:
            risk_violations += 1
        if rc["kill_switch"]:
            kill_switches += 1

        this_step_fills = 0
        if fills["bid_filled"]:
            inventory += rc["size"]
            this_step_fills += 1
        if fills["ask_filled"]:
            inventory -= rc["size"]
            this_step_fills += 1
        if this_step_fills:
            filled_steps += 1
            total_fills += this_step_fills

    return {
        "filled_steps": filled_steps,
        "fill_ratio": filled_steps / len(snapshots),
        "total_fills": total_fills,
        "risk_violations": risk_violations,
        "kill_switches": kill_switches,
        "mean_spread_bps": sum(spread_bps_values) / len(spread_bps_values),
        "max_spread_bps": max(spread_bps_values),
        "final_inventory": inventory,
    }


def main() -> None:
    limits = load_risk_limits()
    with open(SNAPSHOT_FILE, encoding="utf-8") as f:
        snapshots = [json.loads(line) for line in f]

    n = len(snapshots)
    print(f"Dataset: {n} snapshots, {snapshots[0]['timestamp']} to {snapshots[-1]['timestamp']}")
    print(f"Scanning {WINDOW_SIZE}-snapshot windows, stride {STRIDE}...")

    results = []
    for start in range(0, n - WINDOW_SIZE + 1, STRIDE):
        window = snapshots[start : start + WINDOW_SIZE]
        res = run_window(window, limits)
        res["start_idx"] = start
        res["start_ts"] = window[0]["timestamp"]
        res["end_ts"] = window[-1]["timestamp"]
        results.append(res)

    n_windows = len(results)
    n_zero_fill = sum(1 for r in results if r["total_fills"] == 0)
    print(f"Scanned {n_windows} windows. Zero-fill windows: {n_zero_fill} "
          f"({n_zero_fill / n_windows * 100:.1f}%)")

    # Rank by total_fills desc, then by fill_ratio desc as tiebreak.
    ranked = sorted(results, key=lambda r: (-r["total_fills"], -r["fill_ratio"]))

    print("\nTop 15 windows by total fills:")
    print(f"{'start_ts':<27} {'end_ts':<27} {'fills':>6} {'fill_ratio':>10} "
          f"{'mean_bps':>9} {'max_bps':>8} {'risk_v':>7} {'kill':>5}")
    for r in ranked[:15]:
        flag = " <-- overlaps original window" if r["start_ts"] <= ORIGINAL_WINDOW_START_TS <= r["end_ts"] else ""
        print(f"{r['start_ts']:<27} {r['end_ts']:<27} {r['total_fills']:>6} "
              f"{r['fill_ratio']:>10.4f} {r['mean_spread_bps']:>9.2f} "
              f"{r['max_spread_bps']:>8.2f} {r['risk_violations']:>7} {r['kill_switches']:>5}{flag}")

    print(f"\nOriginal tested window started at {ORIGINAL_WINDOW_START_TS} (idx 10000).")


if __name__ == "__main__":
    main()
