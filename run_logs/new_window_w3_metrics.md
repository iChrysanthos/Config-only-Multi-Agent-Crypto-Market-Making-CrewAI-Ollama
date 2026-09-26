# New Window W3 (2026-06-06T04:30:00+00:00 to 2026-06-06T04:59:00+00:00)

| Metric | Baseline Run 1 | Baseline Run 2 | Agentic Run 1 | Agentic Run 2 |
|---|---|---|---|---|
| Net PnL | 18.20 | 18.20 | -5.85 | -5.77 |
| Max Drawdown | 38.80 | 38.80 | 11.68 | 11.68 |
| Fill Ratio | 0.7000 | 0.7000 | 0.9333 | 0.9333 |
| Mean Abs Inventory Deviation (BTC) | 0.077333 | 0.077333 | 0.013642 | 0.014041 |
| Risk Violations Count | 0 | 0 | 3 | 3 |
| Kill-Switch Count | 0 | 0 | 1 | 1 |

## Guardrail-independent raw-output comparison (Agentic runs only)

| Stage | Run | n | Valid JSON % | Mean \|mid dev\| bps | Mean \|spread err\| bps | Mean \|size err\| |
|---|---|---|---|---|---|---|
| quote | 1 | 30 | 100% | 3004.41 | 18.25 | 0.000000 |
| risk | 1 | 30 | 100% | 0.04 | 9.92 | 0.036607 |
| quote | 2 | 30 | 100% | 3004.42 | 19.40 | 0.000000 |
| risk | 2 | 30 | 100% | 0.08 | 9.69 | 0.036607 |