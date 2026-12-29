"""Select one model using only the archived 2016-2025 panel."""
import csv

from backtest import metrics, windows
from models import CANDIDATES, GARCH, advanced
from prices import TICKERS, load
from study import OUT, write_csv

FIELDS = ("ticker", "origin", "target", "steps", "model", "spot", "actual", "p05", "median",
          "p95", "daily_drift", "omega", "alpha", "beta", "next_var")
NEW = (*GARCH, "filtered")


def collect(prices, dates, start, stop, steps):
    history = prices[:start+1]
    for ticker, model, mu, params, q in advanced(history, dates[start], steps):
        j = TICKERS.index(ticker)
        yield (ticker, dates[start], dates[stop], steps, model, prices[start, j], prices[stop, j],
               *q, mu, *params)


def validation(dates, prices):
    if dates[-1] != "2025-12-31":
        raise ValueError("Selection requires the original panel ending in 2025")
    for start, stop in windows(dates, "month"):
        yield from collect(prices, dates, start, stop, 21)


def read(name):
    with (OUT / name).open() as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for key in FIELDS[5:]:
            if r[key]:
                r[key] = float(r[key])
        r["steps"] = int(r["steps"])
    return rows


def select(rows):
    if any(r["target"] >= "2026" for r in rows):
        raise ValueError("Holdout observations cannot enter selection")
    scores = {}
    for model in NEW:
        group = [r for r in rows if r["model"] == model]
        keys = {(r["ticker"], r["target"][:7]) for r in group}
        expected = {(t, f"{y}-{m:02}") for t in TICKERS for y in range(2020, 2026)
                    for m in range(1, 13)}
        if keys != expected or len(group) != len(expected):
            raise ValueError("Incomplete validation grid")
        scores[model] = metrics(group)
    return min(CANDIDATES, key=lambda m: scores[m]["mape"]), scores


if __name__ == "__main__":
    write_csv("development.csv", FIELDS, validation(*load()))
    winner, stats = select(read("development.csv"))
    for m, s in stats.items():
        print(m, s)
    print("Selected:", winner)
