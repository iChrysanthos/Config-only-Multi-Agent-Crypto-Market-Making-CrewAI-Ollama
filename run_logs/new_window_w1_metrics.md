# New Window W1 (2026-06-05T06:00:00+00:00 to 2026-06-05T06:29:00+00:00)

| Metric | Baseline Run 1 | Baseline Run 2 | Agentic Run 1 | Agentic Run 2 |
|---|---|---|---|---|
| Net PnL | 133.40 | 133.40 | 9.18 | 13.09 |
| Max Drawdown | 128.53 | 128.53 | 19.53 | 20.61 |
| Fill Ratio | 0.7333 | 0.7333 | 0.6667 | 0.6333 |
| Mean Abs Inventory Deviation (BTC) | 0.178667 | 0.178667 | 0.026760 | 0.029849 |
| Risk Violations Count | 0 | 0 | 4 | 5 |
| Kill-Switch Count | 0 | 0 | 4 | 5 |

## Guardrail-independent raw-output comparison (Agentic runs only)

| Stage | Run | n | Valid JSON % | Mean \|mid dev\| bps | Mean \|spread err\| bps | Mean \|size err\| |
|---|---|---|---|---|---|---|
| quote | 1 | 30 | 100% | 3.39 | 19.23 | 0.000333 |
| risk | 1 | 30 | 100% | 0.69 | 9.15 | 0.034685 |
| quote | 2 | 30 | 100% | 9.82 | 18.18 | 0.000333 |
| risk | 2 | 30 | 100% | 0.70 | 9.80 | 0.034660 |