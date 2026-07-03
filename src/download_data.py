"""Download raw Binance spot klines for BTCUSDT (public, free, no API key).

Uses a fixed date range by default (not "last N days") so repeated runs
fetch identical data -- required for the assignment brief's reproducible
execution requirement. Source: https://data.binance.vision (documented in
https://github.com/binance/binance-public-data). Only klines/trades/
aggTrades are available for free; there is no free historical bid/ask
(order book) data, hence build_snapshots.py approximates it.
"""

import io
import zipfile
from datetime import date, timedelta
from pathlib import Path

import requests

SYMBOL = "BTCUSDT"
INTERVAL = "1m"
START_DATE = date(2026, 6, 5)
END_DATE = date(2026, 7, 2)  # inclusive; 28 days total

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw" / SYMBOL / INTERVAL
BASE_URL = "https://data.binance.vision/data/spot/daily/klines"

KLINE_COLUMNS = [
    "open_time",
    "open",
    "high",
    "low",
    "close",
    "volume",
    "close_time",
    "quote_volume",
    "count",
    "taker_buy_volume",
    "taker_buy_quote_volume",
    "ignore",
]


def daterange(start: date, end: date):
    for n in range((end - start).days + 1):
        yield start + timedelta(days=n)


def download_day(day: date) -> Path:
    filename = f"{SYMBOL}-{INTERVAL}-{day.isoformat()}"
    out_csv = RAW_DIR / f"{filename}.csv"
    if out_csv.exists():
        return out_csv

    url = f"{BASE_URL}/{SYMBOL}/{INTERVAL}/{filename}.zip"
    response = requests.get(url, timeout=30)
    response.raise_for_status()

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(response.content)) as zf:
        csv_name = zf.namelist()[0]
        with zf.open(csv_name) as src, open(out_csv, "wb") as dst:
            dst.write(src.read())
    return out_csv


def main() -> None:
    days = list(daterange(START_DATE, END_DATE))
    print(
        f"Downloading {len(days)} day(s) of {SYMBOL} {INTERVAL} klines "
        f"({START_DATE} to {END_DATE})..."
    )
    for day in days:
        path = download_day(day)
        print(f"  {day}: {path}")
    print("Done.")


if __name__ == "__main__":
    main()
