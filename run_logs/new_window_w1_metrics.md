# New Window W1 (2026-06-05T06:00:00+00:00 to 2026-06-05T06:29:00+00:00)

| Metric | Baseline Run 1 | Baseline Run 2 | Agentic Run 1 | Agentic Run 2 |
|---|---|---|---|---|
| Net PnL | 133.40 | 133.40 | 6.45 | 9.20 |
| Max Drawdown | 128.53 | 128.53 | 17.93 | 19.61 |
| Fill Ratio | 0.7333 | 0.7333 | 0.7000 | 0.6333 |
| Mean Abs Inventory Deviation (BTC) | 0.178667 | 0.178667 | 0.023100 | 0.026956 |
| Risk Violations Count | 0 | 0 | 3 | 5 |
| Kill-Switch Count | 0 | 0 | 3 | 5 |

## Guardrail-independent raw-output comparison (Agentic runs only)

| Stage | Run | n | Valid JSON % | Mean \|mid dev\| bps | Mean \|spread err\| bps | Mean \|size err\| |
|---|---|---|---|---|---|---|
| quote | 1 | 30 | 100% | 6.59 | 18.44 | 0.000333 |
| risk | 1 | 30 | 100% | 0.73 | 8.19 | 0.034685 |
| quote | 2 | 30 | 100% | 6.54 | 18.43 | 0.000333 |
| risk | 2 | 30 | 100% | 0.74 | 9.64 | 0.034547 |