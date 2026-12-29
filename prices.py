"""Build a local panel of six USD closing prices for 2016-2025."""
import csv
import json
import math
import subprocess
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path

import numpy as np

TICKERS = ("AMZN", "AAPL", "NVDA", "JPM", "XOM", "KO")
ROOT = Path(__file__).resolve().parent
PANEL = ROOT / "data/daily.csv"
URL = ("https://query1.finance.yahoo.com/v8/finance/chart/{}"
       "?period1=1451606400&period2=1767225600&interval=1d&events=splits")
YEAR_COUNTS = (252, 251, 251, 252, 253, 252, 251, 250, 252, 250)


def fetch(ticker):
    raw = subprocess.check_output(["curl", "-fsSL", "--retry", "2", "--max-time", "45",
                                   "-A", "Mozilla/5.0", URL.format(ticker)])
    series = json.loads(raw)["chart"]["result"][0]
    if series["meta"]["symbol"] != ticker or series["meta"]["currency"] != "USD":
        raise ValueError(f"Unexpected series for {ticker}")
    values = series["indicators"]["quote"][0]["close"]
    rows = {}
    for ts, close in zip(series["timestamp"], values, strict=True):
        date = datetime.fromtimestamp(ts, timezone.utc).date().isoformat()
        if date in rows or close is None or not math.isfinite(close) or close <= 0:
            raise ValueError(f"Invalid {ticker} observation at {date}")
        rows[date] = f"{close:.6f}"
    return rows


def validate(dates, prices):
    counts = tuple(sum(d.startswith(str(y)) for d in dates) for y in range(2016, 2026))
    if (dates != sorted(set(dates)) or counts != YEAR_COUNTS or len(dates) != sum(counts)
            or dates[0] != "2016-01-04" or dates[-1] != "2025-12-31"):
        raise ValueError("Unexpected session calendar")
    if prices.shape != (len(dates), len(TICKERS)) or not np.all(np.isfinite(prices) & (prices > 0)):
        raise ValueError("Incomplete or invalid panel")
    if (np.abs(np.diff(np.log(prices), axis=0)) > .5).any():
        raise ValueError("Check for a split or data error in this sample")


def load(path=PANEL):
    with path.open() as f:
        reader = csv.reader(f)
        if next(reader) != ["date", *TICKERS]:
            raise ValueError("Expected date and the six tickers in published order")
        rows = list(reader)
    dates = [row[0] for row in rows]
    prices = np.array([row[1:] for row in rows], dtype=float)
    validate(dates, prices)
    return dates, prices


def download():
    series = [fetch(t) for t in TICKERS]
    dates = sorted(series[0])
    if any(sorted(s) != dates for s in series):
        raise ValueError("Stock calendars differ. No forward filling is allowed.")
    PANEL.parent.mkdir(exist_ok=True)
    candidate = PANEL.with_suffix(".tmp")
    with candidate.open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["date", *TICKERS])
        writer.writerows([d, *(s[d] for s in series)] for d in dates)
    load(candidate)
    digest = sha256(candidate.read_bytes()).hexdigest()
    print("Panel SHA-256", digest)
    reference = ROOT / "data/daily.sha256"
    if reference.exists() and digest != reference.read_text().strip():
        raise ValueError(f"Provider history changed. Inspect {candidate} before replacing the panel.")
    candidate.replace(PANEL)


if __name__ == "__main__":
    download()
