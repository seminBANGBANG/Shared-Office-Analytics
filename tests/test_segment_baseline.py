"""인공 표본 전용 기능 검사."""
import sys
import unittest
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from segment_baseline import compare, split, MEAN, SPAN


def fixture():
    rng = np.random.default_rng(123)
    s = pd.DataFrame({"trial_year": np.repeat([2021, 2022], 100),
                      "session_count": np.tile(np.repeat([1, 2], 50), 2),
                      MEAN: np.tile([1., 6.], 100) + rng.uniform(0,.8,200),
                      SPAN: rng.uniform(.1,2.,200), "user_uuid": range(200),
                      "common_eligible": True, "is_primary_split": True})
    s["trial_date"] = pd.to_datetime(s.trial_year.astype(str)+"-03-01")
    s.loc[s.session_count == 1, SPAN] = np.nan
    return s


class TestBaseline(unittest.TestCase):
    def test_counts_and_reproducibility(self):
        s = fixture()
        out = compare(s)
        self.assertEqual(out, compare(s))
        self.assertEqual(out["all"]["n"], 100)
        self.assertEqual(out["refits"], 30)
        self.assertEqual(sum(x["n"] for x in out["gmm"]["profile"].values()), 100)

    def test_no_validation_leak(self):
        s = fixture()
        before = compare(s, 2)
        s.loc[s.trial_year == 2022, MEAN] *= 10
        self.assertEqual(before["rule_hours"], compare(s, 2)["rule_hours"])

    def test_repeated_missing(self):
        s = fixture()
        s.loc[60, SPAN] = np.nan
        with self.assertRaises(ValueError):
            split(s)

    def test_user_leak(self):
        s = fixture()
        s.loc[110, "user_uuid"] = 10
        with self.assertRaises(ValueError):
            split(s)

    def test_paired_d3(self):
        from segment_baseline import d3_compare, KEY
        data = fixture()
        data["trial_date"] += pd.to_timedelta(data.index % 17, unit="D")
        d3 = data[KEY].assign(d3_record=data.index % 3 == 0)
        ctx = data[KEY].assign(relative_day=2, has_any_record=data.index % 2 == 0)
        result = d3_compare(data, d3, ctx)
        self.assertEqual(result["valid"], 100)
        self.assertAlmostEqual(result["rule_minus_gmm"], 0)
        self.assertEqual(len(result["ci95"]), 2)
        with self.assertRaises(ValueError):
            d3_compare(data, d3, ctx.iloc[1:])
