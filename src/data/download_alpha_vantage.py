"""Download daily OHLCV data from Alpha Vantage and save to data/raw/.

Backup / validation source. Requires ALPHA_VANTAGE_API_KEY env variable.
Free key: https://www.alphavantage.co/support/#api-key  (25 req/day, 5 req/min)

Run directly:
    python src/data/download_alpha_vantage.py
"""

import logging
import os
import time
from pathlib import Path

import pandas as pd
import requests

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)

TICKERS = ["AAPL", "MSFT", "SPY"]
START_DATE = "2018-01-01"
RAW_DIR = Path(__file__).resolve().parents[2] / "data" / "raw"
AV_BASE_URL = "https://www.alphavantage.co/query"
# Free tier: 5 requests/minute — 13 s gap keeps us safely under the limit
REQUEST_DELAY_SEC = 13


def get_api_key() -> str:
    key = os.getenv("ALPHA_VANTAGE_API_KEY")
    if not key:
        raise EnvironmentError(
            "ALPHA_VANTAGE_API_KEY is not set.\n"
            "Get a free key at https://www.alphavantage.co/support/#api-key\n"
            "Then set it:  $env:ALPHA_VANTAGE_API_KEY='your_key'  (PowerShell)\n"
            "              export ALPHA_VANTAGE_API_KEY='your_key'  (bash)"
        )
    return key


def download_ticker(ticker: str, api_key: str, start: str = START_DATE) -> pd.DataFrame:
    log.info("Downloading %s from Alpha Vantage", ticker)
    params = {
        "function": "TIME_SERIES_DAILY_ADJUSTED",
        "symbol": ticker,
        "outputsize": "full",
        "datatype": "json",
        "apikey": api_key,
    }
    resp = requests.get(AV_BASE_URL, params=params, timeout=30)
    resp.raise_for_status()
    data = resp.json()

    if "Time Series (Daily)" not in data:
        raise ValueError(f"Unexpected response for {ticker}: {list(data.keys())}")

    records = data["Time Series (Daily)"]
    df = pd.DataFrame.from_dict(records, orient="index")
    df.index = pd.to_datetime(df.index)
    df.index.name = "Date"
    df = df.sort_index()

    # Normalise column names: "1. open" → "Open", "5. adjusted close" → "Adj Close"
    col_map = {
        "1. open": "Open",
        "2. high": "High",
        "3. low": "Low",
        "4. close": "Close",
        "5. adjusted close": "Adj Close",
        "6. volume": "Volume",
        "7. dividend amount": "Dividend",
        "8. split coefficient": "Split",
    }
    df = df.rename(columns=col_map)
    df = df.astype(float)
    df = df[df.index >= start]
    log.info("%s: %d rows, %s to %s", ticker, len(df), df.index[0].date(), df.index[-1].date())
    return df


def save(df: pd.DataFrame, ticker: str) -> Path:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    path = RAW_DIR / f"{ticker}_alpha_vantage.csv"
    df.to_csv(path)
    log.info("Saved → %s", path)
    return path


def main() -> None:
    api_key = get_api_key()
    for i, ticker in enumerate(TICKERS):
        if i > 0:
            log.info("Waiting %ds (rate limit)…", REQUEST_DELAY_SEC)
            time.sleep(REQUEST_DELAY_SEC)
        df = download_ticker(ticker, api_key)
        save(df, ticker)


if __name__ == "__main__":
    main()
