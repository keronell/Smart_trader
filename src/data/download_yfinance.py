"""Download daily OHLCV data from yfinance and save to data/raw/.

Primary data source. Run directly:
    python src/data/download_yfinance.py
"""

import logging
from datetime import date
from pathlib import Path

import pandas as pd
import yfinance as yf

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)

TICKERS = ["AAPL", "MSFT", "SPY"]
START_DATE = "2018-01-01"
END_DATE = date.today().isoformat()
RAW_DIR = Path(__file__).resolve().parents[2] / "data" / "raw"


def download_ticker(ticker: str, start: str = START_DATE, end: str = END_DATE) -> pd.DataFrame:
    log.info("Downloading %s  %s → %s", ticker, start, end)
    df = yf.download(ticker, start=start, end=end, auto_adjust=True, progress=False)
    if df.empty:
        raise ValueError(f"No data returned for {ticker}")
    df.index.name = "Date"
    # yfinance sometimes returns multi-level columns when downloading a single ticker
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    log.info("%s: %d rows, %s to %s", ticker, len(df), df.index[0].date(), df.index[-1].date())
    return df


def save(df: pd.DataFrame, ticker: str) -> Path:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    path = RAW_DIR / f"{ticker}_yfinance.csv"
    df.to_csv(path)
    log.info("Saved → %s", path)
    return path


def main() -> None:
    for ticker in TICKERS:
        df = download_ticker(ticker)
        save(df, ticker)


if __name__ == "__main__":
    main()
