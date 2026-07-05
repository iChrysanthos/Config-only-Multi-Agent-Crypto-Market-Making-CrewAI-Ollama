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

**Conclusion after Run 4**: these changes are best framed as adding
*correctness guarantees* to four of seven pipeline stages (Data, Feature,
Regime, Quoting), and as a controlled diagnostic experiment that
localizes the remaining instability to the Risk agent's own arithmetic
rather than to its inputs -- not as a demonstrated reduction in the
overall instability rate. The natural next test is changing
`risk_check_task`'s own prompt/behaviour (e.g. "if the input quote
already satisfies the limits, return it unchanged" instead of always
recomputing), or applying the same shape/range guardrail pattern to
constrain its reasoning more tightly before the code-level clamp runs.

## Run 5: changing the Risk agent's own prompt/behaviour

Following the Run 4 diagnosis, `risk_check_task`'s prompt (`tasks.yaml`)
was rewritten to stop asking the agent to always recompute a corrected
quote from scratch. It now instructs the agent to first check whether
the proposed bid/ask/size already satisfy every limit and, if so, copy
those exact numbers through **unchanged** -- only correcting the specific
value(s) that are actually out of range otherwise. The identical
30-snapshot window was re-run a fifth time.

| Metric | Run 4 (before) | Run 5 (risk prompt changed) |
|---|---|---|
| Net PnL | -3994.66 | -23007.54 |
| Max Drawdown | 4027.82 | 23047.83 |
| Fill Ratio | 0.2667 | 0.4667 |
| Mean Absolute Inventory Deviation (BTC) | 0.198167 | 0.238667 |
| Risk Violations Count | 21/30 (70.0%) | **8/30 (26.7%)** |
| Kill-Switch Count | 16/30 (53.3%) | **2/30 (6.7%)** |

The core hypothesis was confirmed: Risk Violations Count dropped from
70.0% to 26.7% and Kill-Switch Count from 53.3% to 6.7% -- by far the
largest single change observed across all five runs, and it came from
touching the one stage all four prior rounds of tuning had left alone.

**But a new problem surfaced.** Net PnL and Max Drawdown were an order of
magnitude larger than in any prior run. A separate diagnostic pass (same
window, fresh LLM sampling, per-step logging of every quote against the
snapshot's real mid) showed individually sane quotes throughout and a
normal-magnitude PnL (~-41) with a similar violation/kill-switch count --
so this was not a systemic break, but consistent with one (or a
handful of) outlier steps in the logged run.

**Root cause**: `clamp_quote` only ever checked *relative* properties of
a quote -- spread width in bps, size vs. the size cap -- never whether
its absolute price level is anchored to the real market. A quote can
have a perfectly compliant spread around a completely wrong mid (e.g. an
LLM scale/arithmetic slip) and pass every existing check. Under Runs
1-4, `risk_check_task` always recomputed a new quote from scratch, which
incidentally kept it roughly anchored to a real price context (at the
cost of flagging many false-positive "violations" whenever its own
recomputation drifted). Telling it to trust an already-compliant
upstream quote removed that incidental anchor, so a rare
absolute-price error could now slip through completely undetected and
cause a large simulated loss when marked to the real market price.

## Run 6: closing the gap with a price-sanity guardrail

Added `price_sanity.max_deviation_bps` (500 bps / 5%) to `risk.yaml`.
`risk_check_task`'s own (interpolated) prompt now also embeds the raw
snapshot via `{snapshot}` -- the same trick `data_ingestion_guardrail`
already used -- so `risk_guardrail` can recover the snapshot's *real*
bid/ask, compute a reference mid, and pass it into `clamp_quote`, which
now kill-switches (safe-halts) any quote whose own mid deviates from
that reference by more than the configured tolerance, independent of
what the LLM itself claims. Unit-tested in isolation first (three cases:
a sane anchored quote, a wildly-wrong-price quote, and a spread-only
violation) before spending another LLM run to confirm it behaves as
intended. The identical window was then run a sixth time.

| Metric | Run 5 (before) | Run 6 (+price-sanity guardrail) |
|---|---|---|
| Net PnL | -23007.54 | **-52.71** |
| Max Drawdown | 23047.83 | **106.25** |
| Fill Ratio | 0.4667 | 0.4667 |
| Mean Absolute Inventory Deviation (BTC) | 0.238667 | 0.277132 |
| Risk Violations Count | 8/30 (26.7%) | 12/30 (40.0%) |
| Kill-Switch Count | 2/30 (6.7%) | 1/30 (3.3%) |

Net PnL and Max Drawdown returned to a realistic magnitude while the
Fill Ratio improvement from Run 5 was preserved. Risk Violations Count
is somewhat higher than Run 5's own figure -- expected, since (a) this is
a different stochastic LLM run, and comparing two agentic runs directly
conflates any guardrail effect with ordinary sampling noise (as already
seen between Runs 1-4), and (b) the new check now correctly flags a
class of quote it previously missed entirely, rather than silently
letting it through. Both Run 5 and Run 6 remain far below the ~70%
violation / ~50% kill-switch rate seen in Runs 2-4.

**Conclusion after Runs 5-6**: the diagnostic localization from Run 4
was correct and actionable -- directly changing `risk_check_task`'s
prompt produced the single largest improvement of the whole tuning
arc -- but acting on it uncovered a previously-latent gap in the
code-level guardrail itself (no absolute-price anchor check), which
would not have been found without actually implementing the fix and
running it against real LLM output. This is consistent with the
thesis's central argument in a stronger form: safety in this
architecture is a property of the *code*, not of the LLM's reasoning --
but that code-level safety net is itself something that has to be
iteratively hardened against failure modes not anticipated up front, not
a one-shot guarantee.

## Run 7: reproducibility check on the fixed configuration

Runs 5 and 6 each changed something (the prompt, then the guardrail), so
neither was a clean reproducibility check of the *final* configuration
on its own. Run 7 re-ran the identical window with no code or
configuration changes from Run 6, exactly as was done for Runs 1-2
before any tuning.

| Metric | Run 6 | Run 7 (no changes) |
|---|---|---|
| Net PnL | -52.71 | -54.12 |
| Max Drawdown | 106.25 | 112.11 |
| Fill Ratio | 0.4667 | 0.4667 |
| Mean Absolute Inventory Deviation (BTC) | 0.277132 | 0.277525 |
| Risk Violations Count | 12/30 (40.0%) | 13/30 (43.3%) |
| Kill-Switch Count | 1/30 (3.3%) | 2/30 (6.7%) |

The two runs are close on every metric, in sharp contrast to the large
run-to-run swings observed between Runs 1-4 (e.g. Net PnL flipping sign
and changing by thousands). This is itself informative: it suggests the
fixed configuration's behaviour on this window is now dominated by a
fairly stable set of decisions (quotes usually near the real mid, most
steps compliant) rather than by high-variance LLM output, and that the
Run 6 result was not a favorable one-off sample. It does not, on its
own, establish reproducibility across different market windows -- see
Future Work.
