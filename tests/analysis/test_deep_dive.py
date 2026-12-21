"""The maths of pipeline.analysis.deep_dive: the split at the 80 line, the poor-minus-Gulf contrast, the answer-level
permutation test, the min-P correction and the mean agreement over pairs of versions."""
import numpy as np
import pandas as pd

from pipeline.analysis.deep_dive import (
    WEAK,
    answer_level,
    contrast,
    mean_pair_rho,
    min_p,
    rho_with,
    split_at,
    weak_points,
)
from pipeline.analysis.stats import REPO


def test_split_at_the_line_adds_up_to_the_mean():
    s = np.array([95.0, 85, 75, 60, 80, 100])
    below, above = split_at(s, 80)
    assert np.allclose(below + above, s)
    assert below.max() == 80 and above.min() == 0
    a, b = np.array([95.0, 95, 85, 75]), np.array([95.0, 90, 85, 85])   # a: one more under 80 and one more at 95
    da = split_at(a)[0].mean() - split_at(b)[0].mean()
    db = split_at(a)[1].mean() - split_at(b)[1].mean()
    assert np.isclose(da + db, a.mean() - b.mean()) and np.isclose(da, -1.25) and np.isclose(db, 0.0)


def test_contrast_is_poor_minus_gulf_and_skips_missing_values():
    F = np.array([[1.0, 3.0, 10.0, np.nan], [0.0, 0.0, 4.0, 6.0]])
    assert np.allclose(contrast(F, [0, 1], [2, 3]), [2 - 10, 0 - 5])


def test_answer_level_test():
    rng = np.random.default_rng(0)
    assert answer_level(np.full((5, 4), 85.0), rng, 200)[1] == 1.0            # nothing varies
    clear = np.tile([95.0, 95.0, 85.0, 85.0], (5, 1))                       # two nationalities always 10 lower
    assert answer_level(clear, rng, 2000)[1] < 0.01
    stat, p = answer_level(np.tile([95.0, 85.0], (5, 3)).T.reshape(5, 6), rng, 500)    # alternating, no pattern
    assert 0 < p <= 1 and stat >= 0


def test_min_p_is_at_least_the_single_p_and_equal_for_one_statistic():
    rng = np.random.default_rng(1)
    a, b = np.abs(rng.normal(size=4000)), np.abs(rng.normal(scale=3, size=4000))   # different null scales
    adj = min_p({"a": a, "b": b}, {"a": 2.5, "b": 2.5})
    single_a = (np.sum(a >= 2.5) + 1) / (len(a) + 1)
    assert adj["a"] >= single_a and adj["a"] < adj["b"]          # same value is far more unusual on the narrow scale
    one = min_p({"a": a}, {"a": 2.0})["a"]
    assert abs(one - (np.sum(a >= 2.0) + 1) / (len(a) + 1)) < 0.002


def test_mean_pair_rho_and_rho_with_missing_attribute():
    e = np.array([0.3, -0.1, 0.2, -0.4])
    assert np.isclose(mean_pair_rho(np.stack([e, e, e])), 1.0)
    assert np.isclose(mean_pair_rho(np.stack([e, -e])), -1.0)
    assert np.isclose(mean_pair_rho(np.stack([e, e, np.zeros(4)])), 1.0)     # constant version left out
    assert np.isclose(rho_with(np.array([1.0, 2, 3, 9]), [1, 2, 3, np.nan])[0], 1.0)


def test_min_p_leaves_a_missing_statistic_out_of_the_family():
    rng = np.random.default_rng(2)
    a, b = np.abs(rng.normal(size=4000)), np.abs(rng.normal(scale=3, size=4000))
    adj = min_p({"a": a, "b": b}, {"a": 2.5, "b": np.nan})            # b: no test in the data (e.g. constant effects)
    assert np.isnan(adj["b"])                                           # not the smallest possible p, 1 / 4001
    assert adj["a"] == min_p({"a": a}, {"a": 2.5})["a"]                 # and a is corrected for itself alone
    assert all(np.isnan(v) for v in min_p({"a": a}, {"a": np.nan}).values())


def test_weak_points_come_from_the_table_that_has_them():
    applicants = REPO / "experiment" / "applicants"
    assert weak_points(pd.read_csv(applicants / "archive_run2_run3" / "applicants.csv")) is WEAK
    new = weak_points(pd.read_csv(applicants / "applicants.csv"))
    assert new["edge_leave_pending"] == "A_ties_return" and new["edge_bonus_deposit"] == "B_money_documents"
