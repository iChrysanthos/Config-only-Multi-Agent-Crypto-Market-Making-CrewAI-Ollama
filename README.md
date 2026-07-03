# Config-only Multi-Agent Crypto Market Making (CrewAI + Ollama)

MSc project: a config-only, paper-trading market-making pipeline where agent
roles, tasks, prompts and risk limits live in YAML (`src/config/`), and
CrewAI orchestrates them against a locally running Ollama model. See
`Assignment_Brief_CrewAI_Ollama.pdf` and `TIMELINE.md` for scope and
schedule.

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

## Project layout

```
src/
  config/
    agents.yaml   # 7 agent roles/goals/backstories (Data, Feature, Regime,
                   Quote, Risk, Simulation, Report)
    tasks.yaml    # one task per agent, chained via `context`, with strict
                   JSON output contracts
    risk.yaml     # inventory/spread/size limits, kill-switch, quote
                   baseline and regime defaults -- interpolated into
                   tasks.yaml at kickoff, not hardcoded in Python
  crew.py         # CrewBase class wiring agents.yaml/tasks.yaml/risk.yaml
                   together; the Ollama LLM is a single `@llm` factory
  main.py         # entry point: full 7-agent pipeline on a mock snapshot
  smoke_test.py   # entry point: Data Agent only, on a mock snapshot
```
