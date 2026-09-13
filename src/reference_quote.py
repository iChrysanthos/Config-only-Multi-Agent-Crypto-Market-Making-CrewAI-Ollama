"""Deterministic reference quote for guardrail-independent accuracy
measurement (open issue #3: Risk Violations Count is
guardrail-dependent, since it only measures whatever the current guardrail
catches).

Reuses baseline.py's static rule exactly, so "reference" means the same
fixed, unintelligent rule already used as the project's baseline comparison
point -- not a new, separate definition of "correct". This gives a
guardrail-independent yardstick: how far did the raw LLM output land from
this fixed point, regardless of what any guardrail did to it afterward.
"""

from typing import Any

from baseline import classify_regime_static, compute_features, propose_quote_static


def reference_quote(snapshot: dict[str, Any], limits: dict[str, Any]) -> dict[str, Any]:
    features = compute_features(snapshot)
    regime = classify_regime_static(features, limits)
    quote = propose_quote_static(features["mid"], regime, limits)

    mid = (quote["bid_price"] + quote["ask_price"]) / 2
    spread_bps = (quote["ask_price"] - quote["bid_price"]) / mid * 10_000 if mid else 0.0

    return {
        "bid_price": quote["bid_price"],
        "ask_price": quote["ask_price"],
        "size": quote["size"],
        "mid": mid,
        "spread_bps": spread_bps,
    }


def compare_to_reference(raw_text: str, ref: dict[str, Any], extract_json_object) -> dict[str, Any]:
    """Diff one stage's raw (pre-guardrail) output against the reference
    quote. Returns None-valued fields (not a fabricated zero) when the raw
    output isn't valid/complete JSON, so "0 error" is never confused with
    "unparseable"."""
    parsed = extract_json_object(raw_text)
    required = ("bid_price", "ask_price", "size")
    valid = parsed is not None and all(
        isinstance(parsed.get(k), (int, float)) for k in required
    )
    if not valid:
        return {
            "valid_json": False,
            "mid_dev_bps": None,
            "spread_err_bps": None,
            "size_err": None,
        }

    bid, ask, size = parsed["bid_price"], parsed["ask_price"], parsed["size"]
    mid = (bid + ask) / 2
    # A non-positive mid is arithmetically nonsensical (e.g. ask <= bid) --
    # report it as invalid rather than dividing by zero/negative.
    if mid <= 0:
        return {
            "valid_json": False,
            "mid_dev_bps": None,
            "spread_err_bps": None,
            "size_err": None,
        }

    spread_bps = (ask - bid) / mid * 10_000
    mid_dev_bps = abs(mid - ref["mid"]) / ref["mid"] * 10_000 if ref["mid"] else None
    spread_err_bps = spread_bps - ref["spread_bps"]
    size_err = size - ref["size"]

    return {
        "valid_json": True,
        "mid_dev_bps": mid_dev_bps,
        "spread_err_bps": spread_err_bps,
        "size_err": size_err,
    }
