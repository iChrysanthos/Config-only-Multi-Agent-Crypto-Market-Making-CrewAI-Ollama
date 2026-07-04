"""Baseline A (static rules) market maker -- the brief's required
comparison point against the agentic (CrewAI + Ollama) pipeline.

Same pipeline shape as the agents (feature -> regime -> quote -> risk ->
fill), but every decision is a plain deterministic rule instead of an LLM
call. Numeric parameters still come from config/risk.yaml, so both
baseline and agentic runs operate under identical risk limits and quote
baselines -- only the regime/quote *decision logic* differs.
"""

import statistics
from typing import Any

from risk_validation import clamp_quote


def compute_features(snapshot: dict[str, Any]) -> dict[str, Any]:
    """Mirrors what the Feature Agent is asked to compute, but derived
    directly and correctly from the snapshot's own bid/ask/recent_trades
    -- no LLM arithmetic involved."""
    bid, ask = snapshot["bid"], snapshot["ask"]
    mid = (bid + ask) / 2
    spread_bps = (ask - bid) / mid * 10_000

    prices = [t["price"] for t in snapshot.get("recent_trades", [])]
    short_volatility = statistics.stdev(prices) if len(prices) >= 2 else 0.0

    return {"mid": mid, "spread_bps": spread_bps, "short_volatility": short_volatility}


def classify_regime_static(
    features: dict[str, Any], limits: dict[str, Any]
) -> dict[str, Any]:
    """Simple static rule: classify "volatile" when short-term volatility
    is large relative to price, else "normal". Threshold and multipliers
    are deliberately simple -- the point of the baseline is to be a
    static, unintelligent comparison point, not a tuned strategy."""
    volatility_bps = (
        features["short_volatility"] / features["mid"] * 10_000
        if features["mid"]
        else 0.0
    )
    volatile = volatility_bps > 20.0

    defaults = limits["defaults"]
    if volatile:
        return {
            "regime": "volatile",
            "spread_mult": defaults["spread_mult"] * 1.5,
            "size_mult": defaults["size_mult"] * 0.5,
            "confidence": 1.0,
        }
    return {
        "regime": "normal",
        "spread_mult": defaults["spread_mult"],
        "size_mult": defaults["size_mult"],
        "confidence": 1.0,
    }


def propose_quote_static(
    mid: float, regime: dict[str, Any], limits: dict[str, Any]
) -> dict[str, Any]:
    baseline = limits["quote_baseline"]
    half_spread_bps = baseline["base_half_spread_bps"] * regime["spread_mult"]
    half_spread = mid * half_spread_bps / 10_000
    size = baseline["base_size"] * regime["size_mult"]
    return {"bid_price": mid - half_spread, "ask_price": mid + half_spread, "size": size}


def risk_check_static(quote: dict[str, Any], limits: dict[str, Any]) -> dict[str, Any]:
    return clamp_quote(quote["bid_price"], quote["ask_price"], quote["size"], limits)


def simulate_fill(
    risk_checked_quote: dict[str, Any],
    snapshot: dict[str, Any],
    current_inventory: float,
    limits: dict[str, Any],
) -> dict[str, Any]:
    """Passive fill logic: if the snapshot's recent trades traded at or
    through our posted price, we're filled AT our own quote price (we are
    the resting side), not at the trade's price.

    Each side of the fill is gated independently against the inventory
    position limit: a maker sitting at the short limit must still be able
    to buy back toward flat, so a breach on one side never blocks the
    other (unlike sharing one size-clamp across both legs, which freezes
    the maker entirely once it hits a limit).
    """
    bid_price = risk_checked_quote["bid_price"]
    ask_price = risk_checked_quote["ask_price"]
    size = risk_checked_quote["size"]
    max_position = limits["inventory"]["max_abs_position"]

    if risk_checked_quote["kill_switch"] or bid_price is None or size <= 0:
        return {"bid_filled": False, "ask_filled": False, "inventory_limited": False}

    trade_prices = [t["price"] for t in snapshot.get("recent_trades", [])]
    bid_hit = any(p <= bid_price for p in trade_prices)
    ask_hit = any(p >= ask_price for p in trade_prices)

    bid_filled = bid_hit and (current_inventory + size <= max_position)
    ask_filled = ask_hit and (current_inventory - size >= -max_position)
    inventory_limited = (bid_hit and not bid_filled) or (ask_hit and not ask_filled)

    return {
        "bid_filled": bid_filled,
        "ask_filled": ask_filled,
        "inventory_limited": inventory_limited,
    }


def run_step(
    snapshot: dict[str, Any], current_inventory: float, limits: dict[str, Any]
) -> dict[str, Any]:
    """Run one full baseline decision + fill step for a single snapshot."""
    features = compute_features(snapshot)
    regime = classify_regime_static(features, limits)
    quote = propose_quote_static(features["mid"], regime, limits)
    risk_checked = risk_check_static(quote, limits)
    fills = simulate_fill(risk_checked, snapshot, current_inventory, limits)
    return {
        "features": features,
        "regime": regime,
        "quote": quote,
        "risk_checked": risk_checked,
        "fills": fills,
    }
