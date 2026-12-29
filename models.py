"""Competing one-month return models. Each fit sees data only through its origin."""
from math import sqrt

import numpy as np

from backtest import LOOKBACK
from prices import TICKERS
from study import N, SEED

CANDIDATES = ("pooled_t", "trend_t", "ridge_t", "filtered")
# The drift-only control keeps the original 1000-session mean with GARCH volatility.
GARCH = ("history_t", *CANDIDATES[:3])
DF = 7


def signals(log_prices):
    """One row per stock, computed at the last available close."""
    r = np.diff(log_prices[-253:], axis=0)
    vol = r.std(axis=0).clip(1e-8)
    recent = r[-21:].sum(axis=0)
    trend = r[:-21].sum(axis=0)
    return np.column_stack((recent / (vol * sqrt(21)),
                            trend / (vol * sqrt(231)),
                            (trend - trend.mean()) / (vol * sqrt(231)),
                            r[-21:].std(axis=0) / vol - 1)).clip(-3, 3)


def ridge_drift(log_prices):
    """Non-overlapping 21-session labels ending no later than the forecast origin."""
    ends = range(len(log_prices)-1, 272, -21)
    x = np.vstack([signals(log_prices[:end-20]) for end in ends])
    y = np.concatenate([log_prices[end] - log_prices[end-21] for end in ends])
    center = x.mean(axis=0)
    x -= center
    beta = np.linalg.solve(x.T @ x + 100*np.eye(x.shape[1]), x.T @ (y-y.mean()))
    shift = (signals(log_prices) - center) @ beta
    return (y.mean() + shift.clip(-.03, .03)) / 21


def fit(history):
    """Estimate daily drifts and retain the training returns for both volatility laws."""
    if len(history) < LOOKBACK+1:
        raise ValueError("Need 1001 historical closes")
    log_prices = np.log(history)
    r = np.diff(log_prices[-LOOKBACK-1:], axis=0)
    mu = r.mean(axis=0)
    pooled = (mu + mu.mean()) / 2
    trend = (log_prices[-22] - log_prices[-253]) / 231
    drifts = dict(history_t=mu, pooled_t=pooled,
                  trend_t=.75*pooled + .25*trend,
                  ridge_t=ridge_drift(log_prices))
    return r, drifts


def garch_fit(r):
    """Variance targeting. Choose alpha and persistence by conditional t likelihood."""
    grid = [(a, p-a) for a in (.04, .08, .12) for p in (.94, .98, .995)]
    alpha, beta = np.array(grid).T
    target = r.var(ddof=1)
    if target <= 0:
        raise ValueError("A positive historical variance is required")
    omega = (1-alpha-beta) * target
    v = np.full(len(grid), target)
    loss = np.zeros(len(grid))
    for e2 in (r-r.mean())**2:
        loss += np.log(v) + (DF+1)*np.log1p(e2/((DF-2)*v))
        v = omega + alpha*e2 + beta*v
    i = loss.argmin()
    return (omega[i], alpha[i], beta[i], v[i])


def garch_shocks(params, steps, rng, n=N):
    """Symmetric variance dynamics allow exact antithetic pairs of log shocks."""
    if n % 2:
        raise ValueError("Use an even simulation count")
    omega, alpha, beta, v = params
    total = np.zeros(n//2)
    for _ in range(steps):
        shock = np.sqrt(v*((DF-2)/DF)) * rng.standard_t(DF, n//2)
        total += shock
        v = omega + alpha*shock**2 + beta*v
    return np.r_[total, -total]


def filtered_shocks(r, steps, rng, n=N):
    """Historical residual bootstrap with an EWMA variance updated on every path."""
    v = r.var(ddof=1)
    residuals = []
    for e in r-r.mean():
        residuals.append(e/sqrt(v))
        v = .94*v + .06*e**2
    z = np.asarray(residuals)
    z = (z-z.mean())/z.std()
    total = np.zeros(n)
    for _ in range(steps):
        shock = np.sqrt(v)*z[rng.integers(len(z), size=n)]
        v = .94*v + .06*shock**2
        total += shock
    return total


def stream(origin, steps, j, family):
    return np.random.default_rng([SEED, 2026, int(origin.replace("-", "")), steps, j, family])


def advanced(history, origin, steps, n=N):
    """Generate all estimates before the caller supplies any realized target."""
    train, drifts = fit(history)
    for j, ticker in enumerate(TICKERS):
        spot, r = history[-1, j], train[:, j]
        params = garch_fit(r)
        shocks = garch_shocks(params, steps, stream(origin, steps, j, 0), n)
        q = np.quantile(shocks, [.05, .5, .95])
        for model in GARCH:
            mu = drifts[model][j]
            yield ticker, model, mu, params, spot*np.exp(mu*steps+q)
        shocks = filtered_shocks(r, steps, stream(origin, steps, j, 1), n)
        mu = drifts["pooled_t"][j]
        yield ticker, "filtered", mu, ("",)*4, spot*np.exp(mu*steps+np.quantile(shocks, [.05, .5, .95]))
