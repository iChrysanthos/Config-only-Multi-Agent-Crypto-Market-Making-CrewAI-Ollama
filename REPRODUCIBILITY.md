# Reproducibility: 2 Full Executions

Per the brief's reproducibility requirement, both Baseline A and Agentic
B were run twice, independently, with no code or config changes between
runs. Raw per-run output is archived in `run_logs/`.

## Baseline A: fully reproducible (bit-identical)

`src/run_baseline.py` was run twice over all 40,320 snapshots.
`run_logs/baseline_run1_metrics.md` and `run_logs/baseline_run2_metrics.md`
are byte-for-byte identical:

| Metric | Run 1 | Run 2 |
|---|---|---|
| Net PnL | 7992.08 | 7992.08 |
| Max Drawdown | 913.60 | 913.60 |
| Fill Ratio | 0.1008 | 0.1008 |
| Mean Abs Inventory Deviation | 0.267598 BTC | 0.267598 BTC |
| Risk Violations Count | 217 | 217 |
| Kill-Switch Count | 0 | 0 |

Expected: Baseline A is pure deterministic Python over a fixed, committed
dataset, so re-running it can only ever reproduce the same result.

## Agentic B: numbers vary run-to-run, the qualitative finding does not

`src/run_agentic_backtest.py` was run twice over the identical 30-snapshot
window (2026-06-11T22:40 to 2026-06-11T23:09). Because the decision layer
is a locally-run LLM (llama3.2 via Ollama), exact output is not
deterministic between runs -- this is expected and is itself a finding
discussed in `DATA_NOTES.md` and `THESIS_CHAPTERS_5-7_DRAFT.md`.

| Metric | Run 1 | Run 2 |
|---|---|---|
| Net PnL | 14.76 | -605.88 |
| Max Drawdown | 2.95 | 658.44 |
| Fill Ratio | 0.1333 (4/30) | 0.2000 (6/30) |
| Mean Abs Inventory Deviation | 0.050116 BTC | 0.233920 BTC |
| Risk Violations Count | 25/30 (83.3%) | 21/30 (70.0%) |
| Kill-Switch Count | 19/30 (63.3%) | 13/30 (43.3%) |
| Final Inventory | -0.099810 BTC | -0.270186 BTC |

The exact PnL and inventory path differ substantially (Run 2 even flips
sign on Net PnL), confirming that Agentic B's raw decisions are not
reproducible in the usual sense. Regime classifications also differed
per step between the two runs (Run 1 favored "volatile" on the window's
more active minutes; Run 2 classified several of the same minutes as
"illiquid" instead) -- see `run_logs/agentic_run1_metrics.md` and
`run_logs/agentic_run2_metrics.md` for the full per-step breakdown.

What *is* reproducible across both runs is the qualitative finding that
drives Chapter 6's discussion: a majority of steps triggered a risk
violation (83.3% and 70.0%) and a large fraction hit the kill-switch
(63.3% and 43.3%) in both independent runs, versus 0% for Baseline A in
both. The magnitude varies; the conclusion that this small local model's
raw decisions are unreliable most of the time, and that the code-enforced
guardrail is what keeps the pipeline safe regardless, held in both runs.

## Files

```
BASELINE_METRICS.md            # Baseline A, full 40320-snapshot run (= run 1 = run 2)
AGENTIC_METRICS.md             # Agentic B, run 1 (kept as the canonical reference copy)
run_logs/
  baseline_run1_metrics.md
  baseline_run2_metrics.md
  agentic_run1_metrics.md
  agentic_run2_metrics.md
```
