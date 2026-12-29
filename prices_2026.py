"""Frozen extension of the original price panel through the close of 28 December 2026."""
import csv
import json
import subprocess
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256

import numpy as np

from prices import PANEL, ROOT, TICKERS, download, load

FILE = PANEL.with_name("daily_2026.csv")
REFERENCE = FILE.with_suffix(".sha256")
URL = ("https://query1.finance.yahoo.com/v8/finance/chart/{}"
       "?period1=1767139200&period2=1798502400&interval=1d&events=splits")
HOLIDAYS = set("01-01 01-19 02-16 04-03 05-25 06-19 07-03 09-07 11-26 12-25".split())
DAYS = [d.isoformat() for i in range(362) if
        (d := date(2026, 1, 1) + timedelta(days=i)).weekday() < 5
        and d.strftime("%m-%d") not in HOLIDAYS]


def fetch(ticker, anchor):
    raw = subprocess.check_output(["curl", "-fsSL", "--retry", "2", "--max-time", "45",
                                   "-A", "Mozilla/5.0", URL.format(ticker)])
    data = json.loads(raw)["chart"]["result"][0]
    if data["meta"]["symbol"] != ticker or data["meta"]["currency"] != "USD":
        raise ValueError("Unexpected symbol or currency")
    if data.get("events", {}).get("splits"):
        raise ValueError(f"Check share basis before appending {ticker}")
    dates = [datetime.fromtimestamp(t, timezone.utc).date().isoformat() for t in data["timestamp"]]
    closes = data["indicators"]["quote"][0]["close"]
    if dates != ["2025-12-31", *DAYS] or len(dates) != len(closes):
        raise ValueError(f"{ticker}: unexpected dates {len(dates)}, {dates[:1]} to {dates[-1:]}")
    if round(closes[0], 6) != anchor:
        raise ValueError(f"{ticker}: share basis differs from the original data")
    return [f"{p:.6f}" for p in closes[1:]]


def verify(path):
    with path.open() as f:
        reader = csv.reader(f)
        if next(reader) != ["date", *TICKERS]:
            raise ValueError("Unexpected price columns")
        rows = list(reader)
    if [r[0] for r in rows] != DAYS:
        raise ValueError("Missing, unordered or unexpected trading dates")
    prices = np.array([r[1:] for r in rows], dtype=float)
    if prices.shape != (len(DAYS), 6) or not np.all(np.isfinite(prices) & (prices > 0)):
        raise ValueError("Incomplete or invalid panel")
    if REFERENCE.exists() and sha256(path.read_bytes()).hexdigest() != REFERENCE.read_text().strip():
        raise ValueError(f"Price history differs from published run. Inspect {path}.")
    return prices


def panel(refresh=False):
    if not PANEL.exists():
        download()
    if sha256(PANEL.read_bytes()).hexdigest() != (ROOT/"data/daily.sha256").read_text().strip():
        raise ValueError("Original panel changed")
    dates, prices = load()
    if refresh or not FILE.exists():
        series = [fetch(t, p) for t, p in zip(TICKERS, prices[-1])]
        candidate = FILE.with_suffix(".tmp")
        with candidate.open("w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["date", *TICKERS])
            w.writerows(zip(DAYS, *series, strict=True))
        verify(candidate)
        candidate.replace(FILE)
    return dates + DAYS, np.vstack([prices, verify(FILE)])


if __name__ == "__main__":
    dates, prices = panel(refresh=True)
    print(dates[-1], prices[-1])
