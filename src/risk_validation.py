"""Deterministic risk validation, shared by the Risk Agent's CrewAI
guardrail and the static baseline (src/baseline.py).

Per the brief's Risk Agent spec ("hard checks and corrections ... inventory
limit, min-max spread, kill-switch"), the numeric limits in
config/risk.yaml must be enforced in code, not just described in the
prompt. DATA_NOTES.md's sample replay showed the local LLM's own
arithmetic is unreliable even when it produces syntactically valid JSON
(e.g. a negative spread), so `clamp_quote` re-derives and clamps the
values itself rather than trusting any upstream (LLM or rule-based)
computation.
"""

import json
from pathlib import Path
from typing import Any

import yaml
from crewai.tasks.task_output import TaskOutput

CONFIG_DIR = Path(__file__).resolve().parent / "config"


def load_risk_limits() -> dict[str, Any]:
    with open(CONFIG_DIR / "risk.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def extract_json_object(text: str) -> dict[str, Any] | None:
    """Find and parse the first balanced {...} block in text, tolerating
    markdown fences and explanatory prose around it (observed in
    DATA_NOTES.md's sample replay)."""
    start = text.find("{")
    if start == -1:
        return None
    depth = 0
    for i in range(start, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                try:
                    parsed = json.loads(text[start : i + 1])
                except json.JSONDecodeError:
                    return None
                return parsed if isinstance(parsed, dict) else None
    return None


def safe_halt() -> dict[str, Any]:
    return {
        "bid_price": None,
        "ask_price": None,
        "size": 0,
        "risk_violation": True,
        "kill_switch": True,
    }


def clamp_quote(
    bid: Any,
    ask: Any,
    size: Any,
    limits: dict[str, Any],
    reference_mid: float | None = None,
) -> dict[str, Any]:
    """Deterministically enforce config/risk.yaml spread/size limits on a
    proposed quote, regardless of who/what computed bid/ask/size. Never
    raises -- returns a safe kill-switch dict for anything unusable.

    Inventory position limits are deliberately NOT handled here: they are
    a per-fill-direction concern (a maker at the short limit must still be
    allowed to buy back toward flat), not a single size shared by both
    legs of the quote -- see `baseline.apply_inventory_limit` /
    `simulate_fill`, which gate each side of the fill independently.

    `reference_mid` (the snapshot's real market mid, when available) is
    checked separately from spread: a quote can have a perfectly valid
    spread_bps around a mid that is itself anchored to the wrong absolute
    price (e.g. a scale/unit error), which spread/size checks alone can't
    catch since they only look at the quote relative to itself. Found via
    Run 5 (see TUNING_COMPARISON.md): after risk_check_task started
    trusting already-compliant upstream quotes instead of always
    recomputing, one such outlier passed both spread and size checks and
    caused a single-step PnL swing of ~-23000 in an otherwise-small
    30-step window.
    """
    if not all(isinstance(v, (int, float)) for v in (bid, ask, size)):
        return safe_halt()
    if bid <= 0 or ask <= 0 or ask <= bid:
        return safe_halt()

    mid = (bid + ask) / 2

    if reference_mid is not None and reference_mid > 0:
        deviation_bps = abs(mid - reference_mid) / reference_mid * 10_000
        if deviation_bps > limits["price_sanity"]["max_deviation_bps"]:
            return safe_halt()

    max_size = limits["quote_baseline"]["base_size"] * limits["size"]["max_mult"]
    min_bps, max_bps = limits["spread"]["min_bps"], limits["spread"]["max_bps"]

    spread_bps = (ask - bid) / mid * 10_000
    violation = False

    if not (min_bps <= spread_bps <= max_bps):
        violation = True
        clamped_bps = min(max(spread_bps, min_bps), max_bps)
        half = mid * clamped_bps / 10_000 / 2
        bid, ask = mid - half, mid + half

    if size < 0:
        violation = True
        size = 0.0
    elif size > max_size:
        violation = True
        size = max_size

    return {
        "bid_price": round(bid, 2),
        "ask_price": round(ask, 2),
        "size": round(size, 6),
        "risk_violation": violation,
        "kill_switch": False,
    }


def risk_guardrail(output: TaskOutput) -> tuple[bool, str]:
    """CrewAI guardrail wrapper: extract JSON from the Risk Agent's raw
    output and enforce config/risk.yaml limits on it.

    Always returns success=True: an unparseable or nonsensical LLM output
    is corrected to a safe kill-switch state rather than raising, so a bad
    local-model response degrades the pipeline safely instead of crashing
    it or looping on retries the small model may never resolve.

    The real market mid is recovered from the snapshot embedded verbatim
    in this task's own (interpolated) description via {snapshot} -- same
    pattern as data_ingestion_guardrail -- and passed to clamp_quote as an
    absolute-price sanity anchor (see clamp_quote's docstring).
    """
    limits = load_risk_limits()
    parsed = extract_json_object(output.raw)
    if parsed is None:
        return True, json.dumps(safe_halt())

    reference_mid = None
    true_snapshot = extract_json_object(output.description)
    if true_snapshot is not None:
        true_bid, true_ask = true_snapshot.get("bid"), true_snapshot.get("ask")
        if isinstance(true_bid, (int, float)) and isinstance(true_ask, (int, float)):
            reference_mid = (true_bid + true_ask) / 2

    result = clamp_quote(
        parsed.get("bid_price"),
        parsed.get("ask_price"),
        parsed.get("size"),
        limits,
        reference_mid,
    )
    return True, json.dumps(result)
