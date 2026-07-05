"""Code-enforced guardrails for the Data, Feature, Regime, and Quoting
agents' tasks -- extends the pattern already proven for the Risk agent
(risk_validation.py) to the pipeline stages DATA_NOTES.md's sample
replay showed were unreliable.

TUNING_COMPARISON.md found that tuning Data/Feature/Regime alone did not
move the aggregate risk-violation rate, and diagnosed the Quoting agent
(previously unguarded, on the assumption that the Risk agent's guardrail
downstream already absorbs whatever it produces) as the likely remaining
cause -- `quoting_guardrail` below tests that hypothesis directly.

Simulation/Report are still not exercised by the current backtest
experiments (run_baseline.py / run_agentic_backtest.py replace them with
Python) -- see CLAUDE.md.
"""

import json
from typing import Any

from crewai.tasks.task_output import TaskOutput

from risk_validation import extract_json_object, load_risk_limits


def data_ingestion_guardrail(output: TaskOutput) -> tuple[bool, str]:
    """The Data agent's only job is to copy fields through unchanged, and
    the true snapshot is embedded verbatim in this task's own
    (interpolated) description via the {snapshot} placeholder -- so
    unlike every other stage, we have perfect ground truth available
    here and can just reconstruct the correct answer directly rather
    than trying to validate the LLM's copy."""
    true_snapshot = extract_json_object(output.description)
    if true_snapshot is None:
        # Defensive fallback only -- should not happen since the
        # snapshot is always interpolated into the description.
        parsed = extract_json_object(output.raw) or {}
        return True, json.dumps(parsed)

    result = {
        "timestamp": true_snapshot.get("timestamp"),
        "bid": true_snapshot.get("bid"),
        "ask": true_snapshot.get("ask"),
        "last_price": true_snapshot.get("last_price"),
        "recent_trades": true_snapshot.get("recent_trades", []),
    }
    return True, json.dumps(result)


def feature_extraction_guardrail(output: TaskOutput) -> tuple[bool, str]:
    """No ground truth is available here (the upstream snapshot isn't in
    this task's own description), so this can only catch shape problems
    and the one definitionally-impossible value: spread_bps can never be
    negative. An unparseable/incomplete output is reported as explicit
    nulls rather than a fabricated plausible-looking number -- the
    Regime agent's prompt already instructs it to default conservatively
    when features look unreliable or incomplete."""
    required = ("mid", "spread_bps", "short_volatility", "inventory_proxy")
    parsed = extract_json_object(output.raw)

    if parsed is None or not all(
        isinstance(parsed.get(k), (int, float)) for k in required
    ):
        return True, json.dumps(
            {"mid": None, "spread_bps": None, "short_volatility": None, "inventory_proxy": 0}
        )

    parsed["spread_bps"] = abs(parsed["spread_bps"])
    return True, json.dumps(parsed)


def regime_classification_guardrail(output: TaskOutput) -> tuple[bool, str]:
    """Validate shape/ranges against config/risk.yaml; fall back to the
    exact conservative defaults defined there (matching the brief's own
    example contract) on anything invalid."""
    limits = load_risk_limits()
    defaults = limits["defaults"]
    max_size_mult = limits["size"]["max_mult"]

    parsed = extract_json_object(output.raw)
    fallback = {
        "regime": defaults["regime"],
        "spread_mult": defaults["spread_mult"],
        "size_mult": defaults["size_mult"],
        "confidence": defaults["confidence"],
    }

    if parsed is None:
        return True, json.dumps(fallback)

    regime = parsed.get("regime")
    spread_mult = parsed.get("spread_mult")
    size_mult = parsed.get("size_mult")
    confidence = parsed.get("confidence")

    valid_shape = (
        regime in ("normal", "volatile", "illiquid")
        and isinstance(spread_mult, (int, float))
        and spread_mult > 0
        and isinstance(size_mult, (int, float))
        and size_mult > 0
        and isinstance(confidence, (int, float))
        and 0 <= confidence <= 1
    )
    if not valid_shape:
        return True, json.dumps(fallback)

    size_mult = min(size_mult, max_size_mult)
    return True, json.dumps(
        {
            "regime": regime,
            "spread_mult": spread_mult,
            "size_mult": size_mult,
            "confidence": confidence,
        }
    )


def quoting_guardrail(output: TaskOutput) -> tuple[bool, str]:
    """No ground-truth mid is available here either (it isn't embedded in
    this task's own description), so this can only catch shape/sanity
    problems -- both prices positive, ask > bid, size non-negative -- not
    verify the quote is well-calibrated to the regime. Falls back to an
    explicit null quote (rather than a fabricated plausible-looking one)
    on anything invalid, so the Risk agent's guardrail downstream sees a
    clean, unambiguous "invalid" signal in its context instead of
    confusing garbage text."""
    fallback = {"bid_price": None, "ask_price": None, "size": None}
    parsed = extract_json_object(output.raw)
    if parsed is None:
        return True, json.dumps(fallback)

    bid, ask, size = parsed.get("bid_price"), parsed.get("ask_price"), parsed.get("size")
    valid = (
        isinstance(bid, (int, float))
        and isinstance(ask, (int, float))
        and isinstance(size, (int, float))
        and bid > 0
        and ask > 0
        and ask > bid
        and size >= 0
    )
    if not valid:
        return True, json.dumps(fallback)

    return True, json.dumps({"bid_price": bid, "ask_price": ask, "size": size})
