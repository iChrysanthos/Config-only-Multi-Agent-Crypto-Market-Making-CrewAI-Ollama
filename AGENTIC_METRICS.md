# Agentic vs Baseline Metrics (Week 9)

Same 30-snapshot contiguous window (2026-06-11T22:40:00+00:00 to 2026-06-11T23:09:00+00:00), same risk.yaml limits and quote baseline, same fill mechanics -- only the regime/quote/risk decision-making differs: Baseline A uses fixed Python rules, Agentic B uses the full CrewAI + Ollama (llama3.2) 5-agent pipeline (Data->Feature->Regime->Quote->Risk).

| Metric | Baseline A | Agentic B |
|---|---|---|
| Net PnL | 0.00 | 14.76 |
| Max Drawdown | 0.00 | 2.95 |
| Fill Ratio | 0.0000 | 0.1333 |
| Mean Abs Inventory Deviation (BTC) | 0.000000 | 0.050116 |
| Risk Violations Count | 0 | 25 |
| Kill-Switch Count | 0 | 19 |
| Final Inventory (BTC) | 0.000000 | -0.099810 |

## Observations

- **Baseline A was completely idle** in this window (0 fills) -- by
  chance this particular 30-minute slice had no trades crossing its
  quotes, which limits how much this single small window alone can say;
  see BASELINE_METRICS.md's full 40320-snapshot run for the statistically
  meaningful baseline picture (10.08% fill ratio there).
- **Agentic B was far less stable**: 25/30 steps (83%) triggered
  `risk_violation` and 19/30 (63%) hit the `kill_switch` safety net --
  meaning the Regime/Quote/Risk agents produced unusable or out-of-bounds
  output nearly two-thirds of the time, and the code-enforced guardrail
  (Week 6) is what kept the pipeline from ever acting on it unsafely.
  Without that guardrail, this run would very likely have placed invalid
  or dangerous quotes.
- **Despite that instability, Agentic B still traded and ended with a
  small positive PnL** (+14.76) -- the guardrail's clamping still let
  sane trades through on the ~37% of steps that weren't kill-switched,
  and regime classification looks directionally plausible (flags
  "volatile" during the window's more active minutes, e.g. steps 9, 12,
  22, 24, 27).
- **Answering the brief's research question on this evidence**: a small
  local LLM (llama3.2) does *not* improve stability over the static
  baseline on its own -- quite the opposite, it is unstable most of the
  time. Its practical safety here comes entirely from the deterministic
  Python guardrail wrapping it, not from the LLM's own reliability. This
  is a legitimate, useful negative-ish result for Chapter 6 (Discussion of
  the Findings): the config-only multi-agent approach is only as stable
  as its code-enforced safety net, not as the LLM's judgment.

## Agentic regime classifications over the window

| step | timestamp | regime (LLM) |
|---|---|---|
| 1 | 2026-06-11T22:40:00+00:00 | normal |
| 2 | 2026-06-11T22:41:00+00:00 | normal |
| 3 | 2026-06-11T22:42:00+00:00 | normal |
| 4 | 2026-06-11T22:43:00+00:00 | normal |
| 5 | 2026-06-11T22:44:00+00:00 | normal |
| 6 | 2026-06-11T22:45:00+00:00 | normal |
| 7 | 2026-06-11T22:46:00+00:00 | normal |
| 8 | 2026-06-11T22:47:00+00:00 | normal |
| 9 | 2026-06-11T22:48:00+00:00 | volatile |
| 10 | 2026-06-11T22:49:00+00:00 | normal |
| 11 | 2026-06-11T22:50:00+00:00 | normal |
| 12 | 2026-06-11T22:51:00+00:00 | volatile |
| 13 | 2026-06-11T22:52:00+00:00 | normal |
| 14 | 2026-06-11T22:53:00+00:00 | normal |
| 15 | 2026-06-11T22:54:00+00:00 | normal |
| 16 | 2026-06-11T22:55:00+00:00 | normal |
| 17 | 2026-06-11T22:56:00+00:00 | illiquid |
| 18 | 2026-06-11T22:57:00+00:00 | normal |
| 19 | 2026-06-11T22:58:00+00:00 | normal |
| 20 | 2026-06-11T22:59:00+00:00 | normal |
| 21 | 2026-06-11T23:00:00+00:00 | normal |
| 22 | 2026-06-11T23:01:00+00:00 | volatile |
| 23 | 2026-06-11T23:02:00+00:00 | normal |
| 24 | 2026-06-11T23:03:00+00:00 | volatile |
| 25 | 2026-06-11T23:04:00+00:00 | normal |
| 26 | 2026-06-11T23:05:00+00:00 | normal |
| 27 | 2026-06-11T23:06:00+00:00 | volatile |
| 28 | 2026-06-11T23:07:00+00:00 | normal |
| 29 | 2026-06-11T23:08:00+00:00 | normal |
| 30 | 2026-06-11T23:09:00+00:00 | normal |

This window is small (LLM latency -- 5 sequential Ollama calls per step) and its own metrics are not directly comparable in scale to BASELINE_METRICS.md's full 40320-snapshot run; the Baseline A column here is Baseline A re-run over this identical small window so the two are apples-to-apples.