"""Regression, timing, data integrity and scoring checks for the 2026 extension."""
import csv
import json
import unittest

import numpy as np

from backtest import metrics, read_rows
from holdout import ALL, PERIODS, paired, period, score_rows
from models import advanced, fit, garch_fit, garch_shocks, ridge_drift
from prices import TICKERS
from prices_2026 import DAYS
from study import OUT
from validate_models import collect, read, select


class Simulation(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(10)
        self.prices = 80*np.exp(rng.normal(.0001, .015, (1030, 6)).cumsum(axis=0))

    def test_no_leakage(self):
        # Including every later return in the perturbation catches end-index errors.
        dates = ["2025-12-31"]*1001 + ["2026-01-30"]*29
        before = list(collect(self.prices, dates, 1000, 1021, 2))
        self.prices[1001:] *= 3
        after = list(collect(self.prices, dates, 1000, 1021, 2))
        for a, b in zip(before, after, strict=True):
            self.assertNotEqual(a[6], b[6])
            self.assertEqual(a[:6]+a[7:], b[:6]+b[7:])

    def test_rescaling_and_pooled_mean(self):
        r, d = fit(self.prices)
        _, other = fit(self.prices*np.arange(1, 7))
        for k in d:
            np.testing.assert_allclose(d[k], other[k], atol=1e-12)
        np.testing.assert_allclose(d["pooled_t"], (r.mean(0)+r.mean())/2)
        self.assertAlmostEqual(ridge_drift(np.zeros((1001,6)))[0], 0)

    def test_stationarity_and_symmetry(self):
        r = np.diff(np.log(self.prices[:, 0]))
        params = garch_fit(r)
        w, a, b, v = params
        self.assertTrue(w > 0 and v > 0 and a+b < 1)
        self.assertAlmostEqual(w/(1-a-b), r.var(ddof=1))
        q = garch_shocks(params, 21, np.random.default_rng(4), 500)
        np.testing.assert_array_equal(q[:250], -q[250:])
        with self.assertRaises(ValueError):
            garch_shocks(params, 21, np.random.default_rng(4), 501)
        for _, name, mu, _, prices in advanced(self.prices, "2025-12-31", 21, 500):
            if name != "filtered":
                self.assertAlmostEqual(np.log(prices[-1]/prices[1]), np.log(prices[1]/prices[0]))


class PublishedHoldout(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.train = read("development.csv")
        cls.test = read("holdout.csv")

    def test_selection_boundary(self):
        winner, scores = select(self.train)
        self.assertEqual(winner, "pooled_t")
        self.assertAlmostEqual(scores[winner]["mape"], .06873626224430988)
        with self.assertRaises(ValueError):
            select(self.train + self.test[:1])
        with self.assertRaises(ValueError):
            select(self.train[1:])

    def test_calendar_and_price_boundaries(self):
        self.assertEqual(len(DAYS), 248)
        self.assertEqual(DAYS[-1], "2026-12-28")
        self.assertEqual(len(self.test), 78*len(ALL))
        first = {r["ticker"]: r["actual"] for r in read_rows() if r["target"] == "2025-12-31"}
        last = dict(zip(TICKERS, [274.04, 343.76, 141.85, 311.42, 161.40, 94.86]))
        dates = [max(d for d in DAYS if int(d[5:7]) == m) for m in range(1,13)]
        for t in TICKERS:
            for model in ALL:
                rows = [r for r in self.test if r["ticker"] == t and r["model"] == model]
                self.assertEqual([r["target"] for r in rows], dates + dates[-1:])
                self.assertEqual([r["steps"] for r in rows], [21]*11+[19,248])
                self.assertEqual([r["origin"] for r in rows], ["2025-12-31"]+dates[:-1]+["2025-12-31"])
                self.assertEqual(first[t], rows[0]["spot"])
                self.assertEqual(first[t], rows[-1]["spot"])
                self.assertEqual(round(rows[-1]["actual"], 2), last[t])
                self.assertEqual(rows[-1]["actual"], rows[-2]["actual"])
                for a, b in zip(rows[:11], rows[1:12], strict=True):
                    self.assertEqual(a["actual"], b["spot"])
                self.assertEqual([period(r) for r in rows], ["monthly"]*11+list(PERIODS[1:]))
                for r in rows:
                    self.assertTrue(0 < r["p05"] < r["median"] < r["p95"])

    def test_published_scores_and_pairs(self):
        with (OUT/"holdout_scores.csv").open() as f:
            for row, expected in zip(csv.DictReader(f), score_rows(self.test), strict=True):
                for field, x in expected.items():
                    if isinstance(x, str):
                        self.assertEqual(x, row[field])
                    else:
                        self.assertAlmostEqual(x, float(row[field]))
        report = json.loads((OUT/"paired.json").read_text())
        for base in ["gaussian", "unchanged"]:
            stats = paired(self.test, "pooled_t", base)
            np.testing.assert_allclose(stats["ci95"], report["vs_"+base]["ci95"])
            self.assertEqual(len(stats["by_month"]), 11)
            def error(name):
                return metrics([r for r in self.test if period(r)=="monthly" and r["model"]==name])["mape"]
            self.assertAlmostEqual(stats["difference"], error("pooled_t")-error(base))


if __name__ == "__main__":
    unittest.main()
