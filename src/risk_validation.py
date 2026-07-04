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


def _extract_json_object(text: str) -> dict[str, Any] | None:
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


def clamp_quote(bid: Any, ask: Any, size: Any, limits: dict[str, Any]) -> dict[str, Any]:
    """Deterministically enforce config/risk.yaml spread/size limits on a
    proposed quote, regardless of who/what computed bid/ask/size. Never
    raises -- returns a safe kill-switch dict for anything unusable.

    Inventory position limits are deliberately NOT handled here: they are
    a per-fill-direction concern (a maker at the short limit must still be
    allowed to buy back toward flat), not a single size shared by both
    legs of the quote -- see `baseline.apply_inventory_limit` /
    `simulate_fill`, which gate each side of the fill independently.
    """
    if not all(isinstance(v, (int, float)) for v in (bid, ask, size)):
        return safe_halt()
    if bid <= 0 or ask <= 0 or ask <= bid:
        return safe_halt()

    max_size = limits["quote_baseline"]["base_size"] * limits["size"]["max_mult"]
    min_bps, max_bps = limits["spread"]["min_bps"], limits["spread"]["max_bps"]

    mid = (bid + ask) / 2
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
    """
    limits = load_risk_limits()
    parsed = _extract_json_object(output.raw)
    if parsed is None:
        return True, json.dumps(safe_halt())

    result = clamp_quote(
        parsed.get("bid_price"), parsed.get("ask_price"), parsed.get("size"), limits
    )
    return True, json.dumps(result)
