"""Rolling calendar-end forecasts, with an offline Gaussian replay."""
import argparse
import csv
from math import exp, sqrt
from statistics import NormalDist

import numpy as np

from prices import PANEL, TICKERS, download, load
from study import MODELS, N, OUT, SEED, write_csv

LOOKBACK = 1000
HORIZONS = {"month": 21, "year": 252}
METHODS = ("unchanged", *MODELS)
Z = NormalDist().inv_cdf(.95)
FIELDS = ["ticker", "horizon", "origin", "target", "spot", "actual", "mean_log", "sd_log",
          "model", "p05", "median", "p95"]


def windows(dates, horizon):
    """Use calendar endpoints for scoring. The simulation length is fixed in advance."""
    prefix = 7 if horizon == "month" else 4
    ends = [i for i in range(len(dates)) if i == len(dates)-1 or
            dates[i][:prefix] != dates[i+1][:prefix]]
    for start, stop in zip(ends, ends[1:]):
        if dates[stop][:4] >= "2020":
            if start < LOOKBACK:
                raise ValueError("Incomplete estimation window")
            yield start, stop


def generator(ticker, steps, origin, model):
    return np.random.default_rng([SEED, TICKERS.index(ticker), steps,
                                  int(origin.replace("-", "")), METHODS.index(model)])


def empirical_sums(r, steps, block, rng, n=N):
    """Sum sampled blocks directly, including the final partial block."""
    cycle = np.r_[r, r[:block-1]]
    total = np.zeros(n)
    for offset in range(0, steps, block):
        k = min(block, steps-offset)
        if k == 1:
            pool = r
        else:
            pool = np.lib.stride_tricks.sliding_window_view(cycle, k)[:len(r)].sum(axis=1)
        total += pool[rng.integers(len(r), size=n)]
    return total


def quantiles(model, spot, mu, sd, steps, rng, r=None, n=N):
    if model == "unchanged":
        radius = Z * sd * sqrt(steps)
        return spot * exp(-radius), spot, spot * exp(radius)
    if model == "gaussian":
        draws = rng.normal(steps * mu, sqrt(steps) * sd, n)
    else:
        block = {"iid": 1, "block10": 10}[model]
        draws = empirical_sums(r, steps, block, rng, n)
    return spot * np.exp(np.quantile(draws, [.05, .5, .95]))


def forecast(ticker, horizon, dates, prices, start, stop, n=N):
    steps = HORIZONS[horizon]
    r = np.diff(np.log(prices[start-LOOKBACK:start+1]))
    spot, mu, sd = prices[start], r.mean(), r.std(ddof=1)
    for model in METHODS:
        rng = generator(ticker, steps, dates[start], model)
        lo, mid, hi = quantiles(model, spot, mu, sd, steps, rng, r, n)
        yield (ticker, horizon, dates[start], dates[stop], spot, prices[stop],
               mu, sd, model, lo, mid, hi)


def run(dates, prices):
    for horizon in HORIZONS:
        for j, ticker in enumerate(TICKERS):
            for start, stop in windows(dates, horizon):
                yield from forecast(ticker, horizon, dates, prices[:, j], start, stop)


def read_rows():
    with (OUT / "forecasts.csv").open() as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        for key in (*FIELDS[4:8], *FIELDS[9:]):
            row[key] = float(row[key])
    return rows


def replay(rows):
    """Regenerate the Gaussian distribution from saved fits, without daily inputs."""
    count = 0
    for row in rows:
        if row["model"] != "gaussian":
            continue
        steps = HORIZONS[row["horizon"]]
        rng = generator(row["ticker"], steps, row["origin"], "gaussian")
        q = quantiles("gaussian", row["spot"], row["mean_log"], row["sd_log"], steps, rng)
        np.testing.assert_allclose(q, [row[k] for k in ("p05", "median", "p95")], rtol=1e-9)
        count += 1
    if count != 468:
        raise ValueError(f"Expected 468 forecasts, found {count}")
    print(f"Reproduced {count} Gaussian forecasts from archived fits.")


def metrics(rows):
    a = np.array([[r[k] for k in ("spot", "actual", "p05", "median", "p95")] for r in rows])
    spot, actual, lo, mid, hi = a.T
    error = mid-actual
    miss = np.maximum(lo-actual, 0) + np.maximum(actual-hi, 0)
    # Normalize width and Winkler score by the price known at the origin.
    return dict(n=len(rows), mae_usd=np.abs(error).mean(), rmse_usd=np.sqrt(np.mean(error**2)),
                mape=np.mean(np.abs(error)/actual), origin_scaled_mae=np.mean(np.abs(error)/spot),
                coverage=np.mean(miss == 0),
                width=np.mean((hi-lo)/spot), winkler=np.mean((hi-lo+20*miss)/spot),
                beats_spot=int(np.sum(np.abs(error) < np.abs(spot-actual))))


def scores(rows):
    for horizon in HORIZONS:
        for model in METHODS:
            group = [r for r in rows if r["model"] == model and r["horizon"] == horizon]
            for ticker in ("all", *TICKERS):
                sample = [r for r in group if ticker == "all" or r["ticker"] == ticker]
                for year in ("all", *map(str, range(2020, 2026))):
                    if ticker != "all" and year != "all":
                        continue
                    subset = [r for r in sample if year == "all" or r["target"].startswith(year)]
                    yield dict(horizon=horizon, model=model, ticker=ticker, year=year, **metrics(subset))


def compare(rows, period, model):
    horizon = "year" if len(period) == 4 else "month"
    matches = [r for r in rows if r["model"] == model and r["horizon"] == horizon
               and r["target"].startswith(period)]
    if len(matches) != len(TICKERS):
        raise ValueError("Choose YYYY or YYYY-MM within 2020 through 2025.")
    print(f"\n{model}  {matches[0]['origin']} to {matches[0]['target']}  USD")
    print("Stock    Start     P05   Median     P95   Actual    APE")
    for r in matches:
        dollars = " ".join(f"{r[k]:7.2f}" for k in ("spot", "p05", "median", "p95", "actual"))
        print(f"{r['ticker']:5}  {dollars}  {abs(r['median']/r['actual']-1):6.2%}")


def sensitivity(rows):
    for horizon, steps in HORIZONS.items():
        group = [r for r in rows if r["horizon"] == horizon and r["model"] == "gaussian"]
        for omitted in ("none", *map(str, range(2020, 2026))):
            sample = [r for r in group if not r["target"].startswith(omitted)]
            spot, y, mu, sd = np.array([[r[k] for k in ("spot", "actual", "mean_log", "sd_log")]
                                        for r in sample]).T
            exact = spot * np.exp(mu*steps)
            hits = np.abs(np.log(y/exact)) <= Z*sd*sqrt(steps)
            yield (horizon, omitted, len(sample), np.mean(abs(spot/y-1)), metrics(sample)["mape"],
                   np.mean(abs(exact/y-1)), int(hits.sum()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", action="store_true", help="Refit from daily prices, fetching if absent")
    parser.add_argument("--period", default="2025", help="YYYY or YYYY-MM to inspect, 2020-2025")
    parser.add_argument("--model", choices=METHODS, default="gaussian")
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True)
    if args.full:
        if not PANEL.exists():
            download()
        write_csv("forecasts.csv", FIELDS, run(*load()))
    rows = read_rows()
    if not args.full:
        replay(rows)
    results = list(scores(rows))
    write_csv("scores.csv", results[0].keys(), (s.values() for s in results))
    write_csv("sensitivity.csv", ["horizon", "omitted_year", "n", "unchanged_mape",
                                  "gaussian_mape", "exact_mape", "exact_hits"], sensitivity(rows))
    print("Period  Model        Count    MAPE    90% coverage")
    for s in results:
        if s["ticker"] == s["year"] == "all":
            print(f"{s['horizon']:7} {s['model']:11} {s['n']:5}  {s['mape']:7.2%}  {s['coverage']:9.2%}")

    compare(rows, args.period, args.model)


if __name__ == "__main__":
    main()
