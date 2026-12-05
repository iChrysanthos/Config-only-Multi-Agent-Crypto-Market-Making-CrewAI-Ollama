# Config-only Multi-Agent Crypto Market Making (CrewAI + Ollama)

[![Language](https://img.shields.io/badge/Language-Python%203.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Framework](https://img.shields.io/badge/Framework-CrewAI-FF5A50)](https://www.crewai.com/)
[![LLM](https://img.shields.io/badge/LLM-Ollama%20(llama3.2)-6E40C9)](https://ollama.com/)
[![Data](https://img.shields.io/badge/Data-Binance%20BTCUSDT%201m-F0B90B)](https://data.binance.vision/)
![Trading](https://img.shields.io/badge/Trading-Paper%20only-E67E22)
![MSc Thesis](https://img.shields.io/badge/MSc%20Thesis-Cyprus%20University%20of%20Technology-2E7D32)
[![License](https://img.shields.io/badge/License-MIT-4CAF50)](LICENSE)

[![English](https://img.shields.io/badge/-English-0969DA?style=for-the-badge)](README.md)
[![Ελληνικά](https://img.shields.io/badge/-%CE%95%CE%9B%CE%9B%CE%97%CE%9D%CE%99%CE%9A%CE%91-6E7781?style=for-the-badge)](README.el.md)

MSc project: a config-only, paper-trading market-making pipeline where agent
roles, tasks, prompts and risk limits live in YAML (`src/config/`), and
CrewAI orchestrates them against a locally running Ollama model. See
`TIMELINE.md` for the schedule.

## 1. Set up the environment

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Copy `.env.example` to `.env` and adjust if needed:

```
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2
```

## 2. Run Ollama

Install Ollama (https://ollama.com/download) if you haven't already. The
desktop app runs the server in the background; from a terminal you can also
start it explicitly and pull a model:

```powershell
ollama serve
ollama pull llama3.2
ollama list
```

`OLLAMA_MODEL` in `.env` must match a model you've actually pulled.

## 3. Run the smoke test

Exercises just the Data Agent against a mock snapshot, to confirm the
CrewAI -> Ollama -> response path works before any real market data is
wired in:

```powershell
.\.venv\Scripts\python.exe src\smoke_test.py
```

Expect a single line of strict JSON echoing the mock snapshot fields
(`timestamp`, `bid`, `ask`, `last_price`, `recent_trades`).

## 4. Run the full pipeline (mock data)

Runs all 7 agents (Data -> Feature -> Regime -> Quote -> Risk -> Simulation
-> Report) sequentially against a hardcoded mock snapshot:

```powershell
.\.venv\Scripts\python.exe src\main.py
```

This is a structural/wiring check, not a validated pipeline yet: strict-JSON
output contracts have fallback handling only from Week 7 of `TIMELINE.md`
onward, so a small local model can occasionally produce malformed output at
any step and break the chain. Real market data, `agents.yaml`/`tasks.yaml`
hardening, and risk validation logic are also later-week work per the
timeline.

## 5. Download historical BTCUSDT data (Week 2: data understanding)

Fetches free public data from https://data.binance.vision (no API key
needed) and turns it into snapshots shaped like the Data Agent's expected
input. The date range is a fixed constant in `src/download_data.py` (not
"last N days") so repeated runs are reproducible:

```powershell
.\.venv\Scripts\python.exe src\download_data.py
.\.venv\Scripts\python.exe src\build_snapshots.py
```

This writes raw daily kline CSVs to `data/raw/` and one formatted snapshot
per minute to `data/snapshots/BTCUSDT-1m-<start>-<end>.jsonl`. Both are
committed to the repo (not gitignored) so the exact dataset used for
experiments is preserved even if Binance later prunes old history --
re-run the scripts only if you want to extend/replace the date range.

**Important limitation**: Binance's free historical data only has
OHLCV/trades, not real historical bid/ask (order book) quotes. `bid` and
`ask` in each snapshot are approximated from the candle's high-low range
as a spread proxy (clamped to 5-50 bps), and `recent_trades` are
synthesized from the candle's volume/trade count rather than being real
individual trades. This is a documented simplifying assumption for the
MVP scope, not real market microstructure data.

## 6. Run the static baseline (Baseline A)

Deterministic, rule-based decision maker (no LLM) over the full
committed dataset -- the brief's required comparison point:

```powershell
.\.venv\Scripts\python.exe src\run_baseline.py
```

Writes `BASELINE_METRICS.md` (Net PnL, Max Drawdown, Fill Ratio, Mean
Absolute Inventory Deviation, Risk Violations Count, Kill-Switch Count).

## 7. Run the agentic backtest (Agentic B) vs Baseline A

Runs the full CrewAI + Ollama 5-agent pipeline (Data -> Feature ->
Regime -> Quote -> Risk) over a fixed, reproducible 30-snapshot window,
with Baseline A re-run over the identical window for an apples-to-apples
comparison:

```powershell
.\.venv\Scripts\python.exe src\run_agentic_backtest.py
```

Writes `AGENTIC_METRICS.md`. Each step here needs 5 sequential local LLM
calls, so this only covers a small window rather than the full dataset
(state -- inventory, cash -- must carry over step to step).

## 8. Risk guardrails (code-enforced safety net)

`src/risk_validation.py` and `src/guardrails.py` wrap 5 of the 7 pipeline
stages (Data, Feature, Regime, Quoting, Risk) with deterministic
validation/correction, wired via CrewAI's `guardrail=` mechanism in
`crew.py` -- the small local LLM's raw output is never trusted directly.
The Risk agent's guardrail (`clamp_quote`) enforces `risk.yaml`'s
inventory/spread/size limits and a price-sanity check (the proposed
quote must be anchored near the snapshot's real market price, not just
internally consistent), falling back to a safe kill-switch state on
anything unparseable or out of bounds.

## Results and experiment write-ups

The experimental history (multiple backtest runs, prompt/guardrail
tuning, reproducibility checks) is documented as it happened, not just
as a final summary:

- `DATA_NOTES.md` -- sample replay of the Data/Feature agents over real
  snapshots, characterizing raw LLM output reliability before any
  guardrails existed.
- `BASELINE_METRICS.md` / `AGENTIC_METRICS.md` -- latest metrics for
  each system.
- `REPRODUCIBILITY.md` -- 2 independent full executions of both
  systems, per the brief's reproducibility requirement.
- `TUNING_COMPARISON.md` -- 7 runs of the matched-window agentic
  backtest across a full tuning/diagnosis/fix arc (prompt tuning,
  guardrail coverage, a rejected hypothesis, the actual root-cause fix,
  and a reproducibility check on the fix), with raw per-run output
  archived in `run_logs/`.

## Project layout

```
src/
  config/
    agents.yaml     # 7 agent roles/goals/backstories (Data, Feature, Regime,
                     Quote, Risk, Simulation, Report)
    tasks.yaml      # one task per agent, chained via `context`, with strict
                     JSON output contracts
    risk.yaml       # inventory/spread/size/price-sanity limits, kill-switch,
                     quote baseline and regime defaults -- interpolated into
                     tasks.yaml at kickoff, not hardcoded in Python
  crew.py           # CrewBase class wiring agents.yaml/tasks.yaml/risk.yaml
                     together; the Ollama LLM is a single `@llm` factory
  risk_validation.py # clamp_quote/risk_guardrail: code-enforced risk limits
                     + price-sanity check, shared by the Risk agent's
                     guardrail and the static baseline
  guardrails.py     # code-enforced guardrails for Data/Feature/Regime/Quote
  baseline.py       # Baseline A (static rules): features/regime/quote/fill
  main.py           # entry point: full 7-agent pipeline on a mock snapshot
  smoke_test.py     # entry point: Data Agent only, on a mock snapshot
  download_data.py  # downloads raw BTCUSDT klines from data.binance.vision
  build_snapshots.py # turns raw klines into Data-Agent-ready snapshots
  replay_sample.py  # Data/Feature agent reliability sample replay (DATA_NOTES.md)
  run_baseline.py   # Baseline A backtest over the full dataset (BASELINE_METRICS.md)
  run_agentic_backtest.py # Agentic B vs Baseline A over a matched window (AGENTIC_METRICS.md)
data/                # committed dataset; regenerate/extend with the two scripts above
  raw/BTCUSDT/1m/*.csv
  snapshots/*.jsonl
run_logs/            # archived raw metrics from each individual backtest run
```

## License

Released under the [MIT License](LICENSE). Copyright © 2026 Chrysanthos Spyrou.

## Disclaimer

This is a research and educational project. It runs paper trading only and never places real orders on any exchange. Nothing in this repository is financial or investment advice, and the software is provided "as is", without warranty of any kind.
