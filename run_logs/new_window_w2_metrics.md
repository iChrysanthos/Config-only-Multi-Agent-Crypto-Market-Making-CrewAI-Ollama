# New Window W2 (2026-06-25T13:45:00+00:00 to 2026-06-25T14:14:00+00:00)

| Metric | Baseline Run 1 | Baseline Run 2 | Agentic Run 1 | Agentic Run 2 |
|---|---|---|---|---|
| Net PnL | 33.11 | 33.11 | 6.98 | 3.52 |
| Max Drawdown | 140.87 | 140.87 | 55.17 | 68.51 |
| Fill Ratio | 0.7333 | 0.7333 | 0.6000 | 0.6667 |
| Mean Abs Inventory Deviation (BTC) | 0.091333 | 0.091333 | 0.034090 | 0.042569 |
| Risk Violations Count | 0 | 0 | 4 | 2 |
| Kill-Switch Count | 0 | 0 | 4 | 2 |

## Guardrail-independent raw-output comparison (Agentic runs only)

| Stage | Run | n | Valid JSON % | Mean \|mid dev\| bps | Mean \|spread err\| bps | Mean \|size err\| |
|---|---|---|---|---|---|---|
| quote | 1 | 30 | 100% | 55.92 | 19.21 | 0.004000 |
| risk | 1 | 30 | 100% | 1.79 | 9.03 | 0.027347 |
| quote | 2 | 30 | 100% | 49.29 | 20.08 | 0.004000 |
| risk | 2 | 30 | 100% | 0.43 | 6.65 | 0.027347 |