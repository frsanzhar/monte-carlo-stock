"""Run or replay the fixed 2026 price experiment. No 2026 scores enter model selection."""
import argparse
import csv
import json

import numpy as np

from backtest import LOOKBACK, METHODS, generator, metrics, quantiles, windows
from models import garch_shocks, stream
from prices import TICKERS
from prices_2026 import DAYS, panel
from study import OUT, SEED, write_csv
from validate_models import FIELDS, NEW, collect, read, select

ALL = (*METHODS, *NEW)
PERIODS = ("monthly", "december", "ytd")
BOOTSTRAPS = 50_000


def cases(dates):
    for start, stop in windows(dates, "month"):
        if dates[stop].startswith("2026") and dates[stop][:7] != "2026-12":
            yield start, stop, 21
    stop = dates.index(DAYS[-1])
    for day in ("2026-11-30", "2025-12-31"):
        start = dates.index(day)
        yield start, stop, stop-start


def period(row):
    if row["target"] == DAYS[-1]:
        return "ytd" if row["origin"] == "2025-12-31" else "december"
    return "monthly"


def run(dates, prices):
    for start, stop, steps in cases(dates):
        yield from collect(prices, dates, start, stop, steps)
        for j, ticker in enumerate(TICKERS):
            r = np.diff(np.log(prices[start-LOOKBACK:start+1, j]))
            spot = prices[start, j]
            for model in METHODS:
                rng = generator(ticker, steps, dates[start], model)
                q = quantiles(model, spot, r.mean(), r.std(ddof=1), steps, rng, r)
                yield (ticker, dates[start], dates[stop], steps, model, spot, prices[stop, j],
                       *q, 0. if model == "unchanged" else r.mean(), "", "", "", "")


def replay(rows, selected):
    """Reconstruct selected distributions from archived origin-specific parameters."""
    for r in rows:
        if r["model"] == selected:
            if selected == "filtered":
                raise ValueError("Filtered simulations require the daily data")
            params = tuple(r[k] for k in ("omega", "alpha", "beta", "next_var"))
            rng = stream(r["origin"], r["steps"], TICKERS.index(r["ticker"]), 0)
            shocks = garch_shocks(params, r["steps"], rng)
            q = r["spot"]*np.exp(r["steps"]*r["daily_drift"] + np.quantile(shocks, [.05,.5,.95]))
            np.testing.assert_allclose(q, [r[k] for k in ("p05", "median", "p95")], rtol=1e-9)


def score_rows(rows):
    for label in PERIODS:
        for model in ALL:
            sample = [r for r in rows if period(r) == label and r["model"] == model]
            for ticker in (("all", *TICKERS) if label == "monthly" else ("all",)):
                sub = [r for r in sample if ticker == "all" or r["ticker"] == ticker]
                yield dict(period=label, model=model, ticker=ticker, **metrics(sub))


def paired(rows, selected, base="gaussian"):
    def errors(model):
        return {(r["target"], r["ticker"]): abs(r["median"]/r["actual"]-1)
                for r in rows if period(r) == "monthly" and r["model"] == model}
    new, old = errors(selected), errors(base)
    if len(new) != 66 or new.keys() != old.keys():
        raise ValueError("Expected matched monthly forecast pairs")
    dates = sorted({d for d, t in new})
    delta = np.array([[new[d,t]-old[d,t] for t in TICKERS] for d in dates])
    months = delta.mean(axis=1)
    rng = np.random.default_rng([SEED, 2026, 11])
    samples = rng.choice(months, size=(BOOTSTRAPS, len(dates))).mean(axis=1)
    limits = np.quantile(samples, [.025, .975])
    omitted = (months.sum()-months)/(len(months)-1)
    return dict(base=base, difference=months.mean(), ci95=list(limits),
                stock_month_wins=int((delta < 0).sum()), month_wins=int((months < 0).sum()),
                by_month=dict(zip(dates, months)), omit_month=dict(zip(dates, omitted)))


def exclusions(rows):
    """Remove stocks only from scoring. Preserve the original six-stock forecasts."""
    for label in ("monthly", "ytd"):
        for model in ALL:
            sample = [r for r in rows if period(r) == label and r["model"] == model]
            for omitted in TICKERS:
                rest = [r for r in sample if r["ticker"] != omitted]
                yield label, model, omitted, len(rest), metrics(rest)["mape"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", action="store_true", help="Refit all models with cached or downloaded daily prices")
    parser.add_argument("--period", default="ytd", choices=["ytd", *[f"2026-{i:02}" for i in range(1,13)]],
                        help="Display the YTD or individual monthly comparison (December is partial)")
    parser.add_argument("--model", choices=ALL, help="Model to inspect, defaults to the selected candidate")
    args = parser.parse_args()
    winner, _ = select(read("development.csv"))
    if args.full:
        write_csv("holdout.csv", FIELDS, run(*panel()))
    rows = read("holdout.csv")
    if not args.full:
        replay(rows, winner)
    scores = list(score_rows(rows))
    write_csv("holdout_scores.csv", scores[0].keys(), (s.values() for s in scores))
    write_csv("omit_stock.csv", ["period", "model", "omitted", "n", "mape"], exclusions(rows))
    report = dict(selected=winner, vs_gaussian=paired(rows, winner), vs_unchanged=paired(rows, winner, "unchanged"))
    (OUT/"paired.json").write_text(json.dumps(report, indent=2, allow_nan=False)+"\n")
    print("Selected using 2020-2025:", winner)
    print("Period     Model         N      MAPE  Coverage    Width     Score")
    for s in scores:
        if s["ticker"] == "all":
            print(f"{s['period']:10} {s['model']:11} {s['n']:3}  {s['mape']:8.3%} "
                  f"{s['coverage']:8.2%} {s['width']:8.2%} {s['winkler']:9.4f}")
    matches = [r for r in rows if r["model"] == (args.model or winner)
               and ("ytd" if period(r) == "ytd" else r["target"][:7]) == args.period]
    print(matches[0]["model"], matches[0]["origin"], "through", matches[0]["target"])
    print("Stock     P05   Median     P95   Actual    Error")
    for r in matches:
        print(f"{r['ticker']:5} {r['p05']:7.2f} {r['median']:8.2f} {r['p95']:7.2f} "
                  f"{r['actual']:8.2f} {abs(r['median']/r['actual']-1):8.2%}")


if __name__ == "__main__":
    main()
