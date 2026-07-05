# Baseline A Metrics (static rules, Week 8)

Deterministic rule-based market maker (no LLM) run over the full committed BTCUSDT dataset (40320 1-minute snapshots, 2026-06-05 to 2026-07-02). Same risk.yaml limits and quote baseline as the agentic pipeline -- only the regime/quote decision logic differs (fixed rule vs LLM).

| Metric | Value |
|---|---|
| Net PnL | 7992.08 |
| Max Drawdown | 913.60 |
| Fill Ratio | 0.1008 |
| Mean Absolute Inventory Deviation | 0.267598 BTC |
| Risk Violations Count | 217 |
| Kill-Switch Count | 0 |
| Final Inventory | 0.460000 BTC |

## Rule used

- Regime: "volatile" if short-term volatility (stdev of recent_trades prices) exceeds 20 bps of mid, else "normal".
- Volatile: spread_mult x1.5, size_mult x0.5 of the config defaults; Normal: config defaults unchanged.
- Quote: base_half_spread_bps/base_size from risk.yaml, scaled by the regime multipliers.
- Risk check: same `risk_validation.clamp_quote` used by the agentic pipeline's guardrail (spread/size limits).
- Fill: passive/resting-order assumption -- filled at our own quote price if any of the snapshot's recent_trades traded at or through it, subject to the inventory position limit gating each side of the fill independently (so the maker can always trade back toward flat even at the limit).

This is intentionally simple and untuned: its purpose is to be a fixed, unintelligent comparison point for the agentic (CrewAI + Ollama) pipeline, not a competitive strategy in its own right.