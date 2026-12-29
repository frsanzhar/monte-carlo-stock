"""Monte Carlo distributions of stock returns and closing-price excursions."""
import csv
import json
from math import erfc, log1p, sqrt
from pathlib import Path

import numpy as np

from prepare import FILE

OUT = Path(__file__).parent / "results"
MODELS = ("gaussian", "iid", "block10")
EVENTS = ("loss", "breach", "drawdown", "gain")
HORIZONS = range(2, 251, 2)
LEVELS = np.arange(1, 201) / 500  # increments of 0.2 percentage points
N, SEED = 100_000, 314159


def history():
    with FILE.open() as f:
        data = list(csv.DictReader(f))
    dates = [r["date"] for r in data]
    prices = np.array([float(r["adjusted_close"]) for r in data])
    if dates != sorted(set(dates)) or not np.all(np.isfinite(prices) & (prices > 0)):
        raise ValueError("Expected unique ordered dates and finite positive prices.")
    origin = next(i for i, d in enumerate(dates) if d >= "2018-01-01") - 1
    if origin < 10 or len(prices) <= origin + max(HORIZONS):
        raise ValueError("Insufficient calibration or evaluation data.")
    return dates, np.diff(np.log(prices)), origin


def simulate(r, model, steps, rng, n=N):
    """One vector of daily log returns at a time, one independent draw per path."""
    mean, sd = r.mean(), r.std(ddof=1)
    if model not in MODELS:
        raise ValueError(model)
    for t in range(steps):
        if model == "gaussian":
            yield rng.normal(mean, sd, n)
        elif model == "iid":
            yield r[rng.integers(len(r), size=n)]
        else:
            if t % 10 == 0:
                start = rng.integers(len(r), size=n)
            yield r[(start + t % 10) % len(r)]


def states(increments):
    """Track all four statistics. The initial close is eligible as a peak."""
    log_price = high = low = worst = 0.0
    for change in increments:
        log_price = log_price + change
        high = np.maximum(high, log_price)
        low = np.minimum(low, log_price)
        worst = np.minimum(worst, log_price - high)
        gain = np.expm1(log_price)
        yield -gain, -np.expm1(low), -np.expm1(worst), gain


def probabilities(values, levels=LEVELS):
    """Count how many thresholds each value reaches, then sum from the top."""
    counts = np.bincount(np.searchsorted(levels, values, side="right"),
                         minlength=len(levels) + 1)
    return np.cumsum(counts[:0:-1])[::-1] / len(values)


def gaussian_loss(r, days, level):
    z = (log1p(-level) - days * r.mean()) / (sqrt(days) * r.std(ddof=1))
    return erfc(-z / sqrt(2)) / 2


def surface(r, model, seed):
    rng = np.random.default_rng(seed)
    cube = np.empty((len(HORIZONS), len(EVENTS), len(LEVELS)))
    bands = {}
    draws = simulate(r, model, max(HORIZONS), rng)
    for day, stats in enumerate(states(draws), 1):
        if day in HORIZONS:
            cube[HORIZONS.index(day)] = [probabilities(values) for values in stats]
        bands[day] = np.quantile(stats[-1], [.05, .5, .95])
    # Joint event requires matching indicators within each individual trajectory.
    gain, dd = stats[3] >= .20, stats[2] >= .30
    return cube, bands, (int(gain.sum()), int(dd.sum()), int((gain & dd).sum()))


def write_csv(name, header, rows):
    with (OUT / name).open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def feature_rows(cubes, actual):
    for i, day in enumerate(HORIZONS):
        for j, event in enumerate(EVENTS):
            for k, threshold in enumerate(LEVELS):
                yield (event, day, round(threshold * 10_000),
                       *(cubes[m][i, j, k] for m in MODELS),
                       int(actual[day - 1, j] >= threshold))


def drawdown20(increments):
    return list(states(increments))[-1][2]


def forecasts(r, origin):
    """Expanding training window. Only the outcome uses the next 20 returns."""
    for start in range(origin, len(r) - 19, 20):
        train = r[:start]
        windows = np.lib.stride_tricks.sliding_window_view(train, 20)
        historical = np.mean(drawdown20(windows.T) >= .1)
        predictions = []
        for i, model in enumerate(MODELS):
            rng = np.random.default_rng([SEED, i] if start == origin else [SEED, i, start])
            dd = drawdown20(simulate(train, model, 20, rng))
            predictions.append(np.mean(dd >= .1))
        realized = drawdown20(r[start:start + 20])
        yield (start, realized, int(realized >= .1), historical, *predictions)


def main():
    OUT.mkdir(exist_ok=True)
    dates, r, origin = history()
    train = r[:origin]
    actual = np.array(list(states(r[origin:origin + max(HORIZONS)])))
    cubes, bands, joint = {}, {}, {}
    for i, model in enumerate(MODELS):
        cubes[model], bands[model], joint[model] = surface(train, model, [SEED, i])
    write_csv("features.csv", ["event", "days", "threshold_bp", *MODELS, "observed"],
              feature_rows(cubes, actual))
    write_csv("paths.csv", ["days", "date", "actual_return", "actual_max_drawdown",
                            *(f"{m}_{q}" for m in MODELS for q in ("p05", "p50", "p95"))],
              ((d, dates[origin+d], actual[d-1, 3], actual[d-1, 2],
                *(q for m in MODELS for q in bands[m][d])) for d in range(1, max(HORIZONS) + 1)))
    write_csv("joint.csv", ["model", "paths", "gain20", "drawdown30", "both"],
              ((m, N, *joint[m]) for m in MODELS))
    rows = list(forecasts(r, origin))
    write_csv("validation.csv", ["origin", "end", "drawdown", "observed", "historical", *MODELS],
              ((dates[s], dates[s+20], *rest) for s, *rest in rows))
    probs = np.array([row[3:] for row in rows])
    outcomes = np.array([row[2] for row in rows])
    scores = ((probs - outcomes[:, None]) ** 2).mean(axis=0)
    exact = gaussian_loss(train, 250, .1)
    stats = dict(seed=SEED, paths_per_model=N, as_of=dates[origin],
                 training_returns=origin, daily_log_mean=train.mean(),
                 daily_log_sd=train.std(ddof=1), annualized_sd=train.std(ddof=1)*sqrt(252),
                 held_out_sessions=len(r)-origin, evaluation_end=dates[origin+250],
                 exact_gaussian_loss_10pct_day250=exact,
                 mc_gaussian_loss_10pct_day250=cubes["gaussian"][-1, 0, 49],
                 zero_log_drift_loss_10pct_day250=gaussian_loss(train - train.mean(), 250, .1),
                 validation_events=int(outcomes.sum()), validation_windows=len(rows),
                 brier=dict(zip(("historical", *MODELS), scores)))
    description = json.dumps(stats, indent=2, allow_nan=False)
    (OUT / "summary.json").write_text(description + "\n")
    print(description)


if __name__ == "__main__":
    main()
