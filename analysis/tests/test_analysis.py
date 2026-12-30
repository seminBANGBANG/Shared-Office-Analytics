import unittest
import numpy as np
import pandas as pd
from src.synthetic_data import generate
from src.features import features, split
from src.segmentation import fit, predict
from src.evaluation import evaluate, psi


class AnalysisTest(unittest.TestCase):
    def setUp(self):
        self.roster, self.events = generate()
        self.train, self.valid, self.later = split(features(self.roster, self.events))

    def test_repeatable(self):
        for a, b in zip(generate(), generate()):
            pd.testing.assert_frame_equal(a, b)
        pd.testing.assert_frame_equal(evaluate(self.train, self.valid, 2),
                                      evaluate(self.train, self.valid, 2))

    def test_invalid(self):
        for bad in [pd.concat([self.events, self.events.iloc[:1]]),
                    self.events.assign(left=self.events.entered),
                    self.events.assign(case=-1)]:
            with self.assertRaises(ValueError):
                features(self.roster, bad)

    def test_temporal_isolation(self):
        self.assertLess(self.train.start.max(), self.valid.start.min())
        self.assertLess(self.valid.start.max(), self.later.start.min())
        models = fit(self.train)
        scaler = models["S"][1]
        expected = self.train.loc[self.train["count"] == 1, "mean"].map(__import__("math").log1p).mean()
        self.assertAlmostEqual(scaler.mean_[0], expected)
        predict(models, self.later.assign(mean=100))
        self.assertAlmostEqual(scaler.mean_[0], expected)

    def test_training_only_and_disjoint_cases(self):
        groups = [self.train, self.valid, self.later]
        self.assertTrue(pd.concat(groups).index.is_unique)
        self.assertEqual(sum(map(len, groups)), len(self.roster))
        models = fit(self.train)
        active = self.train[self.train["count"] > 0]
        from src.segmentation import space
        np.testing.assert_allclose(models["baseline"][0].mean_, space(active).mean())
        columns, scaler, model, _ = models["R"]
        repeated = np.log1p(active.loc[active["count"] > 1, columns])
        np.testing.assert_allclose(scaler.center_, repeated.median())
        np.testing.assert_allclose(scaler.scale_, repeated.quantile(.75) - repeated.quantile(.25))
        before = model.means_.copy()
        predict(models, self.valid.assign(mean=200))
        np.testing.assert_array_equal(model.means_, before)
        self.assertEqual(model.random_state, 73)
        self.assertEqual(models["baseline"][1].random_state, 73)

    def test_review(self):
        models = fit(self.train)
        result = predict(models, self.later)
        empty = self.later["count"] == 0
        self.assertTrue(result.loc[empty, "type"].eq("unassigned").all())
        self.assertTrue(result.loc[empty, "review"].all())
        self.assertTrue((result.review & ~empty).any())
        self.assertTrue(self.train.loc[self.train["count"] == 1, "spread"].isna().all())
        self.assertEqual(psi(self.train["mean"], self.train["mean"]), 0)


if __name__ == "__main__":
    unittest.main()
