"""Turn raw daily kline CSVs into Data-Agent-ready market snapshots.

Binance's free historical data has no real bid/ask -- only OHLCV and
trades. We approximate bid/ask from each candle's high-low range as a
simple volatility-based spread proxy, and synthesize a few recent_trades
from the candle's volume/trade count. This is a documented simplifying
assumption (no real historical order book), not live/real bid-ask data.

Run download_data.py first to populate data/raw/.
"""

import json
from pathlib import Path

import pandas as pd

from download_data import END_DATE, INTERVAL, KLINE_COLUMNS, RAW_DIR, START_DATE, SYMBOL

SNAPSHOT_DIR = Path(__file__).resolve().parent.parent / "data" / "snapshots"
MIN_SPREAD_BPS = 5
MAX_SPREAD_BPS = 50


def load_klines() -> pd.DataFrame:
    frames = [
        pd.read_csv(csv_path, header=None, names=KLINE_COLUMNS)
        for csv_path in sorted(RAW_DIR.glob("*.csv"))
    ]
    if not frames:
        raise FileNotFoundError(
            f"No kline CSVs found in {RAW_DIR} -- run download_data.py first."
        )
    return pd.concat(frames, ignore_index=True).sort_values("open_time")


def row_to_snapshot(row: pd.Series) -> dict:
    close = float(row["close"])
    high, low = float(row["high"]), float(row["low"])

    raw_spread_bps = (high - low) / close * 10_000 * 0.5
    spread_bps = min(max(raw_spread_bps, MIN_SPREAD_BPS), MAX_SPREAD_BPS)
    half_spread = close * spread_bps / 10_000 / 2

    count = int(row["count"]) or 1
    avg_size = round(float(row["volume"]) / count, 6)
    open_price = float(row["open"])

    return {
        "timestamp": pd.to_datetime(row["open_time"], unit="us", utc=True).isoformat(),
        "bid": round(close - half_spread, 2),
        "ask": round(close + half_spread, 2),
        "last_price": close,
        "recent_trades": [
            {"price": round(open_price, 2), "size": avg_size},
            {"price": round((open_price + close) / 2, 2), "size": avg_size},
            {"price": close, "size": avg_size},
        ],
    }


def main() -> None:
    klines = load_klines()
    SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = SNAPSHOT_DIR / f"{SYMBOL}-{INTERVAL}-{START_DATE}-{END_DATE}.jsonl"

    with open(out_path, "w", encoding="utf-8") as f:
        for _, row in klines.iterrows():
            f.write(json.dumps(row_to_snapshot(row)) + "\n")

    print(f"Wrote {len(klines)} snapshots ({INTERVAL} bars) to {out_path}")


if __name__ == "__main__":
    main()
