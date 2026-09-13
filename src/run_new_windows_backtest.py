"""Week 11 deliverable (open issues #2 and #3): reruns
Baseline A and Agentic B over new windows where Baseline A actually trades,
following the same 2-independent-runs reproducibility protocol already used
(see REPRODUCIBILITY.md), and adds guardrail-independent raw pre-guardrail
output logging against a deterministic reference quote.

Windows were chosen by scripts/scan_windows.py -- a full scan of the
committed dataset for 30-snapshot windows with non-zero Baseline A fills,
not hand-picked for a favorable Agentic B outcome. The original matched
window (2026-06-11T22:40, AGENTIC_METRICS.md) had zero Baseline A fills in
both of its runs, so "0% violations" there reflected inactivity, not
stability -- these windows fix that.
"""

import json
import statistics
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from crewai import Crew, Process, Task

from baseline import run_step as baseline_run_step
from crew import MarketMakingCrew, load_risk_inputs
from guardrails import quoting_guardrail
from reference_quote import compare_to_reference, reference_quote
from risk_validation import extract_json_object, load_risk_limits, risk_guardrail
from run_agentic_backtest import backtest as shared_backtest

REPO_ROOT = Path(__file__).resolve().parent.parent
SNAPSHOT_FILE = REPO_ROOT / "data" / "snapshots" / "BTCUSDT-1m-2026-06-05-2026-07-02.jsonl"
METRICS_FILE = REPO_ROOT / "NEW_WINDOWS_METRICS.md"
RUN_LOGS_DIR = REPO_ROOT / "run_logs"

WINDOW_SIZE = 30
N_RUNS = 2  # same reproducibility protocol as REPRODUCIBILITY.md

# (label, start timestamp) -- found via scripts/scan_windows.py, ranked by
# total Baseline A fills over a full scan of the dataset; chosen to span a
# range of conditions (one at the price-sanity/spread clamp ceiling, one
# strong, one moderate) rather than only the single best-fill window.
WINDOWS = [
    ("W1", "2026-06-05T06:00:00+00:00"),
    ("W2", "2026-06-25T13:45:00+00:00"),
    ("W3", "2026-06-06T04:30:00+00:00"),
]


def load_all_snapshots() -> list[dict[str, Any]]:
    with open(SNAPSHOT_FILE, encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def window_for(snapshots: list[dict[str, Any]], start_ts: str) -> list[dict[str, Any]]:
    idx = next(i for i, s in enumerate(snapshots) if s["timestamp"] == start_ts)
    return snapshots[idx : idx + WINDOW_SIZE]


def make_logging_guardrail(real_guardrail, sink: list, key: str):
    """Wrap a guardrail to also stash output.raw (the PRE-correction text)
    into sink before delegating to the real guardrail, unchanged."""

    def wrapped(output):
        sink.append((key, output.raw))
        return real_guardrail(output)

    return wrapped


def run_agentic_step_logged(
    market_making: MarketMakingCrew,
    snapshot: dict[str, Any],
    current_inventory: float,
    risk_inputs: dict[str, Any],
    limits: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    raw_events: list = []
    quoting_task_logged = Task(
        config=market_making.tasks_config["quoting_task"],
        guardrail=make_logging_guardrail(quoting_guardrail, raw_events, "quote"),
    )
    risk_task_logged = Task(
        config=market_making.tasks_config["risk_check_task"],
        guardrail=make_logging_guardrail(risk_guardrail, raw_events, "risk"),
    )
    mini_crew = Crew(
        agents=[
            market_making.data_agent(), market_making.feature_agent(),
            market_making.regime_agent(), market_making.quote_agent(),
            market_making.risk_agent(),
        ],
        tasks=[
            market_making.data_ingestion_task(), market_making.feature_extraction_task(),
            market_making.regime_classification_task(), quoting_task_logged, risk_task_logged,
        ],
        process=Process.sequential,
        verbose=False,
    )
    inputs = {"snapshot": json.dumps(snapshot), "current_inventory": current_inventory, **risk_inputs}
    result = mini_crew.kickoff(inputs=inputs)
    risk_checked = json.loads(result.tasks_output[-1].raw)

    regime_label = None
    try:
        regime_raw = result.tasks_output[2].raw
        s, e = regime_raw.find("{"), regime_raw.rfind("}")
        regime_label = json.loads(regime_raw[s : e + 1]).get("regime")
    except Exception:
        regime_label = None

    ref = reference_quote(snapshot, limits)
    raw_by_key = dict(raw_events)
    comparisons = {
        stage: compare_to_reference(raw_by_key.get(stage, ""), ref, extract_json_object)
        for stage in ("quote", "risk")
    }

    return risk_checked, {"regime": regime_label, "comparisons": comparisons}


def aggregate_comparisons(extra_log: list, stage: str) -> dict[str, Any]:
    entries = [e["comparisons"][stage] for e in extra_log if e and e.get("comparisons")]
    n = len(entries)
    n_valid = sum(1 for e in entries if e["valid_json"])
    mid_devs = [abs(e["mid_dev_bps"]) for e in entries if e["mid_dev_bps"] is not None]
    spread_errs = [abs(e["spread_err_bps"]) for e in entries if e["spread_err_bps"] is not None]
    size_errs = [abs(e["size_err"]) for e in entries if e["size_err"] is not None]
    return {
        "n": n,
        "valid_pct": (n_valid / n * 100) if n else 0.0,
        "mean_abs_mid_dev_bps": statistics.fmean(mid_devs) if mid_devs else None,
        "mean_abs_spread_err_bps": statistics.fmean(spread_errs) if spread_errs else None,
        "mean_abs_size_err": statistics.fmean(size_errs) if size_errs else None,
    }


def run_one_window(
    label: str,
    window: list[dict[str, Any]],
    limits: dict[str, Any],
    risk_inputs: dict[str, Any],
) -> dict[str, Any]:
    print(f"\n=== Window {label}: {window[0]['timestamp']} to {window[-1]['timestamp']} ===")

    def baseline_decide(snap, inv):
        step = baseline_run_step(snap, inv, limits)
        return step["risk_checked"], step["regime"]["regime"]

    baseline_runs = []
    for run_i in range(1, N_RUNS + 1):
        print(f"  Baseline A run {run_i}/{N_RUNS}...")
        baseline_runs.append(shared_backtest(window, limits, baseline_decide))

    market_making = MarketMakingCrew()
    agentic_runs = []
    for run_i in range(1, N_RUNS + 1):
        step_count = 0

        def agentic_decide(snap, inv, _run_i=run_i):
            nonlocal step_count
            step_count += 1
            print(f"  Agentic B run {_run_i}/{N_RUNS} [{step_count}/{len(window)}] {snap['timestamp']}")
            return run_agentic_step_logged(market_making, snap, inv, risk_inputs, limits)

        agentic_runs.append(shared_backtest(window, limits, agentic_decide))

    return {
        "label": label,
        "start_ts": window[0]["timestamp"],
        "end_ts": window[-1]["timestamp"],
        "baseline_runs": baseline_runs,
        "agentic_runs": agentic_runs,
    }


def write_run_log(window_result: dict[str, Any]) -> None:
    RUN_LOGS_DIR.mkdir(exist_ok=True)
    label = window_result["label"]
    path = RUN_LOGS_DIR / f"new_window_{label.lower()}_metrics.md"
    lines = [
        f"# New Window {label} ({window_result['start_ts']} to {window_result['end_ts']})",
        "",
        "| Metric | Baseline Run 1 | Baseline Run 2 | Agentic Run 1 | Agentic Run 2 |",
        "|---|---|---|---|---|",
    ]

    def row(name, key, fmt="{:.4f}"):
        b1, b2 = window_result["baseline_runs"][0][key], window_result["baseline_runs"][1][key]
        a1, a2 = window_result["agentic_runs"][0][key], window_result["agentic_runs"][1][key]
        return f"| {name} | {fmt.format(b1)} | {fmt.format(b2)} | {fmt.format(a1)} | {fmt.format(a2)} |"

    lines.append(row("Net PnL", "net_pnl", "{:.2f}"))
    lines.append(row("Max Drawdown", "max_drawdown", "{:.2f}"))
    lines.append(row("Fill Ratio", "fill_ratio"))
    lines.append(row("Mean Abs Inventory Deviation (BTC)", "mean_abs_inventory_deviation", "{:.6f}"))
    lines.append(
        f"| Risk Violations Count | {window_result['baseline_runs'][0]['risk_violations_count']} | "
        f"{window_result['baseline_runs'][1]['risk_violations_count']} | "
        f"{window_result['agentic_runs'][0]['risk_violations_count']} | "
        f"{window_result['agentic_runs'][1]['risk_violations_count']} |"
    )
    lines.append(
        f"| Kill-Switch Count | {window_result['baseline_runs'][0]['kill_switch_count']} | "
        f"{window_result['baseline_runs'][1]['kill_switch_count']} | "
        f"{window_result['agentic_runs'][0]['kill_switch_count']} | "
        f"{window_result['agentic_runs'][1]['kill_switch_count']} |"
    )
    lines.append("")
    lines.append("## Guardrail-independent raw-output comparison (Agentic runs only)")
    lines.append("")
    lines.append("| Stage | Run | n | Valid JSON % | Mean \\|mid dev\\| bps | Mean \\|spread err\\| bps | Mean \\|size err\\| |")
    lines.append("|---|---|---|---|---|---|---|")
    for run_i, run_res in enumerate(window_result["agentic_runs"], 1):
        for stage in ("quote", "risk"):
            agg = aggregate_comparisons(run_res["extra_log"], stage)
            mid = f"{agg['mean_abs_mid_dev_bps']:.2f}" if agg["mean_abs_mid_dev_bps"] is not None else "n/a"
            spr = f"{agg['mean_abs_spread_err_bps']:.2f}" if agg["mean_abs_spread_err_bps"] is not None else "n/a"
            siz = f"{agg['mean_abs_size_err']:.6f}" if agg["mean_abs_size_err"] is not None else "n/a"
            lines.append(f"| {stage} | {run_i} | {agg['n']} | {agg['valid_pct']:.0f}% | {mid} | {spr} | {siz} |")

    path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {path}")


def write_summary(all_results: list[dict[str, Any]]) -> None:
    lines = [
        "# New Windows: Baseline A vs Agentic B (Week 11)",
        "",
        "Follow-up for open issues #2 (unfair baseline comparison -- the "
        "original matched window had zero Baseline A fills in both runs) and #3 "
        "(Risk Violations Count is guardrail-dependent). Windows chosen by "
        "`scripts/scan_windows.py`, a full scan of the committed dataset for "
        f"{WINDOW_SIZE}-snapshot windows with non-zero Baseline A fills -- not "
        "hand-picked for a favorable Agentic B outcome. Same risk.yaml limits, quote "
        "baseline, and fill mechanics as all prior runs; each system run "
        f"{N_RUNS} times independently per window (same reproducibility protocol as "
        "REPRODUCIBILITY.md). Per-window raw logs in `run_logs/new_window_*_metrics.md`.",
        "",
    ]

    for wr in all_results:
        lines.append(f"## Window {wr['label']}: {wr['start_ts']} to {wr['end_ts']}")
        lines.append("")
        lines.append("| Metric | Baseline A (mean of 2 runs) | Agentic B (mean of 2 runs) |")
        lines.append("|---|---|---|")

        def mean_row(name, key, fmt="{:.4f}"):
            b = statistics.fmean(r[key] for r in wr["baseline_runs"])
            a = statistics.fmean(r[key] for r in wr["agentic_runs"])
            return f"| {name} | {fmt.format(b)} | {fmt.format(a)} |"

        lines.append(mean_row("Net PnL", "net_pnl", "{:.2f}"))
        lines.append(mean_row("Max Drawdown", "max_drawdown", "{:.2f}"))
        lines.append(mean_row("Fill Ratio", "fill_ratio"))
        lines.append(mean_row("Mean Abs Inventory Deviation (BTC)", "mean_abs_inventory_deviation", "{:.6f}"))
        b_rv = statistics.fmean(r["risk_violations_count"] for r in wr["baseline_runs"])
        a_rv = statistics.fmean(r["risk_violations_count"] for r in wr["agentic_runs"])
        lines.append(f"| Risk Violations Count (mean) | {b_rv:.1f} | {a_rv:.1f} |")
        b_ks = statistics.fmean(r["kill_switch_count"] for r in wr["baseline_runs"])
        a_ks = statistics.fmean(r["kill_switch_count"] for r in wr["agentic_runs"])
        lines.append(f"| Kill-Switch Count (mean) | {b_ks:.1f} | {a_ks:.1f} |")
        lines.append("")

        lines.append("Guardrail-independent raw output vs. deterministic reference quote "
                      "(Agentic B, mean of 2 runs):")
        lines.append("")
        lines.append("| Stage | Valid JSON % | Mean \\|mid dev\\| bps | Mean \\|spread err\\| bps | Mean \\|size err\\| |")
        lines.append("|---|---|---|---|---|")
        for stage in ("quote", "risk"):
            aggs = [aggregate_comparisons(r["extra_log"], stage) for r in wr["agentic_runs"]]
            valid_pct = statistics.fmean(a["valid_pct"] for a in aggs)
            mids = [a["mean_abs_mid_dev_bps"] for a in aggs if a["mean_abs_mid_dev_bps"] is not None]
            sprs = [a["mean_abs_spread_err_bps"] for a in aggs if a["mean_abs_spread_err_bps"] is not None]
            sizs = [a["mean_abs_size_err"] for a in aggs if a["mean_abs_size_err"] is not None]
            mid_s = f"{statistics.fmean(mids):.2f}" if mids else "n/a"
            spr_s = f"{statistics.fmean(sprs):.2f}" if sprs else "n/a"
            siz_s = f"{statistics.fmean(sizs):.6f}" if sizs else "n/a"
            lines.append(f"| {stage} | {valid_pct:.0f}% | {mid_s} | {spr_s} | {siz_s} |")
        lines.append("")

    METRICS_FILE.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nWrote {METRICS_FILE}")


def main() -> None:
    load_dotenv()
    limits = load_risk_limits()
    risk_inputs = load_risk_inputs()
    snapshots = load_all_snapshots()

    all_results = []
    for label, start_ts in WINDOWS:
        window = window_for(snapshots, start_ts)
        result = run_one_window(label, window, limits, risk_inputs)
        all_results.append(result)
        write_run_log(result)

    write_summary(all_results)
    print("\nDone.")


if __name__ == "__main__":
    main()
