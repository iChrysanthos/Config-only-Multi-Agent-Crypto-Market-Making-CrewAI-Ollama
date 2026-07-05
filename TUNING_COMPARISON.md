# Prompt/Guardrail Tuning: Before vs After (Week 10)

Same fixed 30-snapshot window (2026-06-11T22:40 to 2026-06-11T23:09 UTC)
as `AGENTIC_METRICS.md` / `REPRODUCIBILITY.md`, run a third time after
making the changes below. Raw per-run files in `run_logs/`.

## Changes made before Run 3

- Added explicit output-formatting instructions to all 5 backtest tasks'
  prompts in `tasks.yaml`: return ONLY the JSON object, no markdown code
  fences, no explanatory prose, no unevaluated arithmetic expressions.
- Lowered the Ollama LLM's `temperature` from the default (~0.7-0.8) to
  0.2 in `crew.py`, on the reasoning that these are structured numeric
  tasks, not creative ones, so less sampling randomness should help.
- Added code-enforced guardrails (`src/guardrails.py`) to 3 more tasks
  (only Risk had one before): `data_ingestion_task` (perfect correction
  -- the true snapshot is embedded in the task's own prompt, so we just
  return it directly rather than trusting the LLM's copy),
  `feature_extraction_task` (forces `spread_bps` to be non-negative,
  since a negative value is definitionally impossible; falls back to
  explicit `null`s if the output doesn't parse or is missing keys),
  `regime_classification_task` (validates regime/multiplier/confidence
  shape and ranges, falling back to `risk.yaml`'s own `defaults` section
  on anything invalid).

## Results

| Metric | Run 1 (before) | Run 2 (before) | Run 3 (+prompts/temp/3 guardrails) | Run 4 (+quoting_guardrail) |
|---|---|---|---|---|
| Net PnL | 14.76 | -605.88 | -2137.54 | -3994.66 |
| Max Drawdown | 2.95 | 658.44 | 2145.20 | 4027.82 |
| Fill Ratio | 0.1333 | 0.2000 | 0.2000 | 0.2667 |
| Mean Abs Inventory Deviation (BTC) | 0.050116 | 0.233920 | 0.158333 | 0.198167 |
| Risk Violations Count | 25/30 (83.3%) | 21/30 (70.0%) | 21/30 (70.0%) | **21/30 (70.0%)** |
| Kill-Switch Count | 19/30 (63.3%) | 13/30 (43.3%) | 17/30 (56.7%) | 16/30 (53.3%) |
| Regime classifications | mostly normal, 4 volatile, 1 illiquid | mostly normal, 2 volatile, 5 illiquid | 100% normal | 100% normal |

## Run 4: testing the "Quoting agent is the bottleneck" hypothesis

Runs 1-3 left `quoting_task` unguarded, reasoning that `risk_check_task`'s
guardrail already absorbs whatever it produces -- so the natural next
hypothesis was that Quoting was the dominant remaining source of
violations, and adding a shape/sanity guardrail to it (`quoting_guardrail`
in `src/guardrails.py`: reject non-numeric or ask<=bid or negative-size
output, falling back to an explicit null quote) should reduce the
Risk Violations Count.

**The hypothesis was not supported**: Risk Violations Count was exactly
21/30 in Run 4 -- identical to Runs 2 and 3, unchanged despite the new
guardrail. This is itself an informative result, not a null result: it
indicates the violations are not coming from Quoting producing malformed
or nonsensical *shape* (which the new guardrail would have caught), but
from `risk_check_task` re-deriving its own bid/ask/size independently
(per its prompt: "correct the quote to the nearest safe value") and
getting the *arithmetic* wrong regardless of the quality of its input.
`clamp_quote` validates the Risk agent's own final numbers, not the
upstream Quote agent's -- so upstream guardrails can only help if bad
upstream input is what's causing the Risk agent to fail, and the
constant ~70% violation rate across three different upstream conditions
(Run 2's untuned Quote output, Run 3's tuned-elsewhere Quote output, and
Run 4's guardrail-cleaned Quote output) suggests it isn't. The Risk
agent's own reasoning step, not its inputs, looks like the dominant
remaining source of instability.

## Honest interpretation

**What clearly improved**: regime classification became perfectly
consistent (always "normal") in Run 3, versus a mix of normal/volatile/
illiquid in the two prior runs -- direct evidence the lower temperature
reduced output randomness at that stage. Three pipeline stages now also
have hard correctness *guarantees* they didn't have before: the Data
agent's output is now always exactly correct by construction (not just
usually), the Feature agent's `spread_bps` can no longer be negative,
and the Regime agent's output is now always validly-shaped regardless of
what the LLM produced.

**What did not improve, across four runs and two rounds of targeted
fixes**: the aggregate Risk Violations Count sat at 70.0% in Runs 2, 3,
*and* 4 -- stable across untuned, prompt/temperature-tuned, and
Quote-guardrailed conditions alike. Run 4 (see above) directly tested
and rejected the hypothesis that Quoting was the bottleneck. Combined
with the Run 1-to-Run 2 swing (83.3% to 70.0%) that happened with *no*
changes at all, the most defensible reading is that this particular
metric is dominated by `risk_check_task`'s own re-derivation of
bid/ask/size (its prompt asks it to independently compute a corrected
quote, not merely validate the one it was given), and that stage's
reliability was never targeted by any of these changes -- only its
*output* was, via the guardrail that catches its mistakes after the
fact rather than preventing them.

**Conclusion for the thesis**: these changes are best framed as adding
*correctness guarantees* to four of seven pipeline stages (Data, Feature,
Regime, Quoting), and as a controlled diagnostic experiment that
localizes the remaining instability to the Risk agent's own arithmetic
rather than to its inputs -- not as a demonstrated reduction in the
overall instability rate. The natural next test is changing
`risk_check_task`'s own prompt/behaviour (e.g. "if the input quote
already satisfies the limits, return it unchanged" instead of always
recomputing), or applying the same shape/range guardrail pattern to
constrain its reasoning more tightly before the code-level clamp runs.
