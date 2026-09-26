# New Windows: Baseline A vs Agentic B (Week 11)

Follow-up for open issues #2 (unfair baseline comparison -- the original matched window had zero Baseline A fills in both runs) and #3 (Risk Violations Count is guardrail-dependent). Windows chosen by `scripts/scan_windows.py`, a full scan of the committed dataset for 30-snapshot windows with non-zero Baseline A fills -- not hand-picked for a favorable Agentic B outcome. Same risk.yaml limits, quote baseline, and fill mechanics as all prior runs; each system run 2 times independently per window (same reproducibility protocol as REPRODUCIBILITY.md). Per-window raw logs in `run_logs/new_window_*_metrics.md`.

## Window W1: 2026-06-05T06:00:00+00:00 to 2026-06-05T06:29:00+00:00

| Metric | Baseline A (mean of 2 runs) | Agentic B (mean of 2 runs) |
|---|---|---|
| Net PnL | 133.40 | 11.13 |
| Max Drawdown | 128.53 | 20.07 |
| Fill Ratio | 0.7333 | 0.6500 |
| Mean Abs Inventory Deviation (BTC) | 0.178667 | 0.028304 |
| Risk Violations Count (mean) | 0.0 | 4.5 |
| Kill-Switch Count (mean) | 0.0 | 4.5 |

Guardrail-independent raw output vs. deterministic reference quote (Agentic B, mean of 2 runs):

| Stage | Valid JSON % | Mean \|mid dev\| bps | Mean \|spread err\| bps | Mean \|size err\| |
|---|---|---|---|---|
| quote | 100% | 6.61 | 18.70 | 0.000333 |
| risk | 100% | 0.70 | 9.48 | 0.034672 |

## Window W2: 2026-06-25T13:45:00+00:00 to 2026-06-25T14:14:00+00:00

| Metric | Baseline A (mean of 2 runs) | Agentic B (mean of 2 runs) |
|---|---|---|
| Net PnL | 33.11 | 5.25 |
| Max Drawdown | 140.87 | 61.84 |
| Fill Ratio | 0.7333 | 0.6333 |
| Mean Abs Inventory Deviation (BTC) | 0.091333 | 0.038329 |
| Risk Violations Count (mean) | 0.0 | 3.0 |
| Kill-Switch Count (mean) | 0.0 | 3.0 |

Guardrail-independent raw output vs. deterministic reference quote (Agentic B, mean of 2 runs):

| Stage | Valid JSON % | Mean \|mid dev\| bps | Mean \|spread err\| bps | Mean \|size err\| |
|---|---|---|---|---|
| quote | 100% | 52.60 | 19.65 | 0.004000 |
| risk | 100% | 1.11 | 7.84 | 0.027347 |

## Window W3: 2026-06-06T04:30:00+00:00 to 2026-06-06T04:59:00+00:00

| Metric | Baseline A (mean of 2 runs) | Agentic B (mean of 2 runs) |
|---|---|---|
| Net PnL | 18.20 | -5.81 |
| Max Drawdown | 38.80 | 11.68 |
| Fill Ratio | 0.7000 | 0.9333 |
| Mean Abs Inventory Deviation (BTC) | 0.077333 | 0.013842 |
| Risk Violations Count (mean) | 0.0 | 3.0 |
| Kill-Switch Count (mean) | 0.0 | 1.0 |

Guardrail-independent raw output vs. deterministic reference quote (Agentic B, mean of 2 runs):

| Stage | Valid JSON % | Mean \|mid dev\| bps | Mean \|spread err\| bps | Mean \|size err\| |
|---|---|---|---|---|
| quote | 100% | 3004.41 | 18.82 | 0.000000 |
| risk | 100% | 0.06 | 9.80 | 0.036607 |
