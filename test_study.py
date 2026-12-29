"""Small deterministic checks, plus consistency tests for the saved experiment."""
import csv
import json
import unittest

import numpy as np

from study import (EVENTS, HORIZONS, LEVELS, MODELS, N, OUT, forecasts, history,
                   probabilities, simulate, states)


class Methods(unittest.TestCase):
    def test_peak_and_origin_differ(self):
        # From 100 to 150 to 120, then a new high. The decline stays on record.
        path = np.diff(np.log([100, 150, 120, 160]))
        np.testing.assert_allclose(list(states(path))[-1], [-.6, 0, .2, .6])
        np.testing.assert_allclose(list(states([np.log(.8)]))[-1], [.2, .2, .2, -.2])

    def test_threshold_includes_equality(self):
        sample = np.array([.1, -.1, .5, .2])
        np.testing.assert_array_equal(probabilities(sample, [.1, .2, .4, .6]),
                                      [.75, .5, .25, 0])

    def test_circular_blocks_keep_order(self):
        draws = np.array(list(simulate(np.arange(13.), "block10", 20,
                                       np.random.default_rng(4), n=50)))
        for block in np.split(draws, 2):
            np.testing.assert_equal(np.diff(block, axis=0) % 13, np.ones((9, 50)))
        self.assertTrue((np.diff(draws, axis=0) < 0).any())

    def test_no_future_in_first_forecast(self):
        _, r, t = history()
        future = r.copy()
        future[t:] = -.1
        a, b = (next(forecasts(data, t)) for data in [r, future])
        self.assertNotEqual(a[2], b[2])
        self.assertEqual(a[3:], b[3:])


class PublishedRun(unittest.TestCase):
    def test_grid_and_event_inclusion(self):
        with (OUT / "features.csv").open() as f:
            rows = csv.DictReader(f)
            values = []
            for h in HORIZONS:
                for event in EVENTS:
                    for bp in range(20, 4001, 20):
                        row = next(rows)
                        self.assertEqual((row["event"], int(row["days"]), int(row["threshold_bp"])),
                                         (event, h, bp))
                        values.append([float(row[m]) for m in (*MODELS, "observed")])
            self.assertIsNone(next(rows, None))
        self.assertEqual(len(values), 100_000)
        cube = np.array(values).reshape(len(HORIZONS), 4, len(LEVELS), -1)
        self.assertTrue(((cube >= 0) & (cube <= 1)).all())
        self.assertTrue((np.diff(cube, axis=2) <= 0).all())
        self.assertTrue((np.diff(cube[:, 1:3], axis=0) >= 0).all())
        self.assertTrue((cube[:, 0] <= cube[:, 1]).all())
        self.assertTrue((cube[:, 1] <= cube[:, 2]).all())
        with (OUT / "joint.csv").open() as f:
            for i, row in enumerate(csv.DictReader(f)):
                self.assertEqual(int(row["gain20"]), round(N * cube[-1, 3, 99, i]))
                self.assertEqual(int(row["drawdown30"]), round(N * cube[-1, 2, 149, i]))
                self.assertLessEqual(int(row["both"]), min(int(row["gain20"]), int(row["drawdown30"])))

    def test_analytical_benchmark(self):
        stats = json.loads((OUT / "summary.json").read_text())
        p = stats["exact_gaussian_loss_10pct_day250"]
        estimate = stats["mc_gaussian_loss_10pct_day250"]
        self.assertLess(abs(estimate - p), 4 * np.sqrt(p * (1-p) / N))

    def test_brier_and_windows(self):
        with (OUT / "validation.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 12)
        for last, current in zip(rows, rows[1:]):
            self.assertEqual(last["end"], current["origin"])
        scores = json.loads((OUT / "summary.json").read_text())["brier"]
        for name, score in scores.items():
            self.assertAlmostEqual(score, np.mean([(float(r[name])-int(r["observed"]))**2
                                                   for r in rows]))


if __name__ == "__main__":
    unittest.main()
