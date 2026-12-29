import csv
import unittest

import numpy as np

from backtest import (HORIZONS, LOOKBACK, METHODS, OUT, TICKERS, empirical_sums,
                      forecast, metrics, quantiles, read_rows, scores, sensitivity)
from study import simulate


class ForecastTests(unittest.TestCase):
    def test_block_and_iid_sums_match_daily_simulator(self):
        r = np.linspace(-.04, .06, 17)
        for model, length in [("iid", 1), ("block10", 10)]:
            for h in (21, 252):
                daily = simulate(r, model, h, np.random.default_rng(7), n=50)
                fast = empirical_sums(r, h, length, np.random.default_rng(7), 50)
                np.testing.assert_allclose(sum(daily), fast, atol=1e-12)

    def test_fit_excludes_later_prices_and_stale_history(self):
        dates = ["2019-12-31"] * (LOOKBACK+2) + ["2020-01-31"]
        prices = np.linspace(10., 20., len(dates))
        def sample():
            return list(forecast("AMZN", "month", dates, prices, LOOKBACK+1, LOOKBACK+2, 500))
        before = sample()
        prices[0] = 1
        prices[-1] *= .5
        for x, y in zip(before, sample(), strict=True):
            self.assertNotEqual(x[5], y[5])
            self.assertEqual(x[:5] + x[6:], y[:5] + y[6:])

    def test_scoring_and_boundaries(self):
        rows = [dict(spot=100, actual=p, p05=80, median=100, p95=120) for p in (80, 125)]
        m = metrics(rows)
        self.assertEqual(m["coverage"], .5)
        self.assertAlmostEqual(m["mape"], .225)
        self.assertAlmostEqual(m["winkler"], .9)
        self.assertAlmostEqual(m["mae_usd"], 22.5)

    def test_constant_returns(self):
        for model in METHODS[1:]:
            q = quantiles(model, 100, .001, 0., 21, np.random.default_rng(4),
                          np.full(50, .001), 100)
            np.testing.assert_allclose(q, [100*np.exp(.021)]*3)


class ArchivedRun(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = read_rows()

    def test_complete_pairs(self):
        self.assertEqual(len(self.rows), 468*4)
        for h in HORIZONS:
            for t in TICKERS:
                groups = [[r for r in self.rows if r["horizon"] == h and r["ticker"] == t
                           and r["model"] == m] for m in METHODS]
                base = groups[0]
                self.assertEqual(len(base), 72 if h == "month" else 6)
                self.assertEqual(base[0]["origin"], "2019-12-31")
                self.assertEqual(base[-1]["target"], "2025-12-31")
                for a, b in zip(base, base[1:]):
                    self.assertEqual((a["target"], a["actual"]), (b["origin"], b["spot"]))
                for group in groups:
                    for ref, row in zip(base, group, strict=True):
                        self.assertLess(row["origin"], row["target"])
                        for k in ["origin", "target", "spot", "actual", "mean_log", "sd_log"]:
                            self.assertEqual(row[k], ref[k])
                        self.assertTrue(0 < row["p05"] <= row["median"] <= row["p95"])

    def test_stored_scores_and_analytic_control(self):
        with (OUT / "scores.csv").open() as f:
            for row, expected in zip(csv.DictReader(f), scores(self.rows), strict=True):
                for k, v in expected.items():
                    if isinstance(v, str):
                        self.assertEqual(row[k], v)
                    else:
                        self.assertAlmostEqual(float(row[k]), v)
        for _, _, _, _, mc, exact, _ in sensitivity(self.rows):
            self.assertLess(abs(mc-exact), .001)

    def test_reported_2025_closes(self):
        actual = {r["ticker"]: round(r["actual"], 2) for r in self.rows
                  if r["target"] == "2025-12-31"}
        self.assertEqual(actual, {"AMZN": 230.82, "AAPL": 271.86, "NVDA": 186.50,
                                  "JPM": 322.22, "XOM": 120.34, "KO": 69.91})
