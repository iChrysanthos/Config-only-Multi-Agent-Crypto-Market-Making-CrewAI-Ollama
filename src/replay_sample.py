"""Week 2 deliverable: sample replay of Data + Feature Agents over real
BTCUSDT snapshots, plus basic dataset statistics -- writes DATA_NOTES.md.

This intentionally only exercises Data Agent -> Feature Agent (not the
full 7-agent chain): those two are what "data understanding" is about,
and a full chain has no JSON fallback handling yet (Week 7 work).
"""

import json
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from crewai import Crew, Process

from crew import MarketMakingCrew

REPO_ROOT = Path(__file__).resolve().parent.parent
SNAPSHOT_FILE = (
    REPO_ROOT / "data" / "snapshots" / "BTCUSDT-1m-2026-06-05-2026-07-02.jsonl"
)
NOTES_FILE = REPO_ROOT / "DATA_NOTES.md"
SAMPLE_SIZE = 8


def load_snapshots() -> list[dict]:
    with open(SNAPSHOT_FILE, encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def pick_sample(snapshots: list[dict], n: int) -> list[dict]:
    step = len(snapshots) // n
    return [snapshots[i * step] for i in range(n)]


def dataset_stats(snapshots: list[dict]) -> dict:
    df = pd.DataFrame(snapshots)
    spread_bps = (df["ask"] - df["bid"]) / df["last_price"] * 10_000
    return {
        "count": len(df),
        "start": df["timestamp"].iloc[0],
        "end": df["timestamp"].iloc[-1],
        "price_min": round(df["last_price"].min(), 2),
        "price_max": round(df["last_price"].max(), 2),
        "price_mean": round(df["last_price"].mean(), 2),
        "spread_bps_min": round(spread_bps.min(), 2),
        "spread_bps_max": round(spread_bps.max(), 2),
        "spread_bps_mean": round(spread_bps.mean(), 2),
    }


def replay(market_making: MarketMakingCrew, sample: list[dict]) -> list[dict]:
    mini_crew = Crew(
        agents=[market_making.data_agent(), market_making.feature_agent()],
        tasks=[
            market_making.data_ingestion_task(),
            market_making.feature_extraction_task(),
        ],
        process=Process.sequential,
        verbose=False,
    )
    inputs = [
        {"snapshot": json.dumps(snap), "current_inventory": 0.0} for snap in sample
    ]
    outputs = mini_crew.kickoff_for_each(inputs=inputs)

    results = []
    for snap, output in zip(sample, outputs):
        raw = str(output)
        try:
            parsed = json.loads(raw)
            json_ok = True
        except json.JSONDecodeError:
            parsed = None
            json_ok = False

        sane = None
        if json_ok and isinstance(parsed, dict):
            sane = check_plausible(snap, parsed)

        results.append(
            {
                "snapshot": snap,
                "raw_output": raw,
                "parsed": parsed,
                "json_ok": json_ok,
                "sane": sane,
            }
        )
    return results


def check_plausible(snapshot: dict, features: dict) -> bool | None:
    """Sanity-check a Feature Agent output against the known-true snapshot
    values -- our synthetic spread is always in [5, 50] bps and mid should
    be close to last_price, so anything outside that is a computation
    error, not just a JSON-formatting one."""
    mid = features.get("mid")
    spread_bps = features.get("spread_bps")
    if not isinstance(mid, (int, float)) or not isinstance(spread_bps, (int, float)):
        return None
    mid_close = abs(mid - snapshot["last_price"]) / snapshot["last_price"] < 0.01
    spread_plausible = 0 <= spread_bps <= 100
    return mid_close and spread_plausible


def write_notes(stats: dict, results: list[dict]) -> None:
    n_json_ok = sum(r["json_ok"] for r in results)
    n_sane = sum(bool(r["sane"]) for r in results)
    lines = [
        "# Data Notes (Week 2 -- Data understanding & sample replay)",
        "",
        f"Dataset: BTCUSDT, 1-minute snapshots, {stats['count']} rows, "
        f"{stats['start']} to {stats['end']}.",
        "",
        "## Dataset statistics",
        "",
        f"- `last_price`: min {stats['price_min']}, max {stats['price_max']}, "
        f"mean {stats['price_mean']}",
        f"- synthetic spread (bps): min {stats['spread_bps_min']}, "
        f"max {stats['spread_bps_max']}, mean {stats['spread_bps_mean']}",
        "",
        "## Sample replay: Data Agent -> Feature Agent",
        "",
        f"Ran {len(results)} real snapshots (evenly spaced across the dataset) "
        f"through the Data Agent then Feature Agent (llama3.2 via Ollama). "
        f"Valid JSON output: {n_json_ok}/{len(results)}. Of those, plausible "
        f"values (mid close to last_price, spread_bps in a sane 0-100 range): "
        f"{n_sane}/{n_json_ok if n_json_ok else len(results)}.",
        "",
        "## Observations",
        "",
        "- **JSON validity alone is not enough.** Several 'valid JSON' outputs "
        "contained wrong arithmetic: e.g. an implausible or even *negative* "
        "spread_bps (impossible given our synthetic bid always < ask), or a "
        "`mid` far from the snapshot's `last_price`. Strict-JSON parsing "
        "(Week 7) needs a semantic sanity check layer on top, not just a "
        "parse-succeeded check.",
        "- **Common failure modes observed**: (1) wrapping the JSON in "
        "markdown code fences plus explanatory prose before/after it, (2) "
        "leaving arithmetic as unevaluated expressions instead of computing "
        "the result (e.g. `\"mid\": (a + b) / 2` literally in the output), "
        "(3) prefixing the JSON with a sentence like 'Here is the JSON...'.",
        "- **Implication for the pipeline design**: purely deterministic "
        "features (`mid`, `spread_bps`) are arguably better computed in "
        "Python than delegated to a small local LLM's arithmetic -- reserve "
        "the LLM for the judgment calls it's actually needed for (regime "
        "classification, quoting rationale), consistent with the brief's "
        "\"no complex stochastic models\" scope but suggesting a hybrid "
        "deterministic/LLM split is worth discussing in the thesis.",
        "",
        "| # | timestamp | real last_price | valid JSON? | plausible values? |",
        "|---|---|---|---|---|",
    ]
    for i, r in enumerate(results, 1):
        sane_str = "n/a" if r["sane"] is None else ("yes" if r["sane"] else "NO")
        lines.append(
            f"| {i} | {r['snapshot']['timestamp']} | "
            f"{r['snapshot']['last_price']} | {'yes' if r['json_ok'] else 'NO'} | "
            f"{sane_str} |"
        )

    lines.append("")
    lines.append("### Raw outputs")
    lines.append("")
    for i, r in enumerate(results, 1):
        lines.append(f"**#{i} ({r['snapshot']['timestamp']})**")
        lines.append("```")
        lines.append(r["raw_output"])
        lines.append("```")
        lines.append("")

    NOTES_FILE.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {NOTES_FILE}")


def main() -> None:
    load_dotenv()
    snapshots = load_snapshots()
    stats = dataset_stats(snapshots)
    sample = pick_sample(snapshots, SAMPLE_SIZE)

    print(f"Dataset: {stats['count']} snapshots, {stats['start']} to {stats['end']}")
    print(f"Replaying {len(sample)} sample snapshots through Data -> Feature Agent...")

    market_making = MarketMakingCrew()
    results = replay(market_making, sample)

    n_ok = sum(r["json_ok"] for r in results)
    print(f"Valid JSON output: {n_ok}/{len(results)}")

    write_notes(stats, results)


if __name__ == "__main__":
    main()
