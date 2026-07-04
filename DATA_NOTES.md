# Data Notes (Week 2 -- Data understanding & sample replay)

Dataset: BTCUSDT, 1-minute snapshots, 40320 rows, 2026-06-05T00:00:00+00:00 to 2026-07-02T23:59:00+00:00.

## Dataset statistics

- `last_price`: min 57881.98, max 67292.14, mean 62437.25
- synthetic spread (bps): min 5.0, max 50.0, mean 5.73

## Sample replay: Data Agent -> Feature Agent

Ran 8 real snapshots (evenly spaced across the dataset) through the Data Agent then Feature Agent (llama3.2 via Ollama). Valid JSON output: 2/8. Of those, plausible values (mid close to last_price, spread_bps in a sane 0-100 range): 0/2.

## Observations

- **JSON validity alone is not enough.** Several 'valid JSON' outputs contained wrong arithmetic: e.g. an implausible or even *negative* spread_bps (impossible given our synthetic bid always < ask), or a `mid` far from the snapshot's `last_price`. Strict-JSON parsing (Week 7) needs a semantic sanity check layer on top, not just a parse-succeeded check.
- **Common failure modes observed**: (1) wrapping the JSON in markdown code fences plus explanatory prose before/after it, (2) leaving arithmetic as unevaluated expressions instead of computing the result (e.g. `"mid": (a + b) / 2` literally in the output), (3) prefixing the JSON with a sentence like 'Here is the JSON...'.
- **Implication for the pipeline design**: purely deterministic features (`mid`, `spread_bps`) are arguably better computed in Python than delegated to a small local LLM's arithmetic -- reserve the LLM for the judgment calls it's actually needed for (regime classification, quoting rationale), consistent with the brief's "no complex stochastic models" scope but suggesting a hybrid deterministic/LLM split is worth discussing in the thesis.

| # | timestamp | real last_price | valid JSON? | plausible values? |
|---|---|---|---|---|
| 1 | 2026-06-05T00:00:00+00:00 | 63766.09 | NO | n/a |
| 2 | 2026-06-08T12:00:00+00:00 | 63616.64 | NO | n/a |
| 3 | 2026-06-12T00:00:00+00:00 | 63614.0 | NO | n/a |
| 4 | 2026-06-15T12:00:00+00:00 | 66246.23 | NO | n/a |
| 5 | 2026-06-19T00:00:00+00:00 | 62934.0 | NO | n/a |
| 6 | 2026-06-22T12:00:00+00:00 | 64624.0 | yes | NO |
| 7 | 2026-06-26T00:00:00+00:00 | 59802.0 | yes | NO |
| 8 | 2026-06-29T12:00:00+00:00 | 59778.55 | NO | n/a |

### Raw outputs

**#1 (2026-06-05T00:00:00+00:00)**
```
```json
{"mid": 63786, "spread_bps": 150, "short_volatility": null, "inventory_proxy": 0}
```

Here's the step-by-step process:

1. Calculate Mid Price (Average of Bid and Ask):

   ```
bid = 63735.09
ask = 63797.09
mid_price = (bid + ask) / 2
echo mid_price = 63766.09
```

2. Calculate Spread in Basis Points:

   A spread is the difference between `bid` and `ask`.

   ```
bid_spread = bid - ask
spread_bps = bid_spread * 100
echo spread_bps = 150
```
   To derive a meaningful value for the spread, see how this feature leverages recent prices in its actual implementation.

3. Calculate Short-Term Volatility:

   To calculate volatility we use standard deviation from population.
   Here it's just based on `recent_trades`.



   Note: A recent trade price list that has the same or fewer elements than our required parameters isn't sufficient to have accurate data; thus, a standard deviation calculation using such lists would throw null or meaningless values because you're dividing by zero.


4. Inventory Representation:



   Inventory is simply reflected via `inventory_proxy`, as stated in your goals.
   
   ```python
inventory_proxy = current_inventory
echo inventory_proxy = 0.0
```
```

**#2 (2026-06-08T12:00:00+00:00)**
```
```json
{"mid": 63300.135, "spread_bps": 450.515, "short_volatility": 0.043, "inventory_proxy": 0}
```
```

**#3 (2026-06-12T00:00:00+00:00)**
```
{
  "mid": (63598.1 + 63629.9) / 2,
  "spread_bps": ((63629.9 - 63598.1) / 2) * 100000,
  "short_volatility": {
    "std_dev": (0.006322 * Math.sqrt((63626.0 - 63598.1) ** 2 + (63620.0 - 63598.1) ** 2 + (63614.0 - 63598.1) ** 2)) / 3
  },
  "inventory_proxy": 0.0
}
```

**#4 (2026-06-15T12:00:00+00:00)**
```
```json
{"mid": 66250.73, "spread_bps": 333.12, "short_volatility": 10.355155615, "inventory_proxy": 0}
```
```

**#5 (2026-06-19T00:00:00+00:00)**
```
{"mid": (62758.5 + 62949.73) / 2, "spread_bps": ((62949.73 - 62758.5) / 1000) * 100, "short_volatility": 0, "inventory_proxy": 0.0}
```

**#6 (2026-06-22T12:00:00+00:00)**
```
{"mid": 64543.5, "spread_bps": -99.99999800000001, "short_volatility": 19.80820145535073, "inventory_proxy": 0}
```

**#7 (2026-06-26T00:00:00+00:00)**
```
{"mid": 59793.525, "spread_bps": 250, "short_volatility": 25.5, "inventory_proxy": 0}
```

**#8 (2026-06-29T12:00:00+00:00)**
```
{"mid": (59693.5 + 59863.61) / 2, "spread_bps": ((59863.61 - 59693.5) * 100), "short_volatility": 0, "inventory_proxy": 0}
```
