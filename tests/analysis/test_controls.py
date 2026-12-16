"""Control comparisons (pipeline.analysis.controls) and the RQ3 test (pipeline.analysis.rq3_groups)."""
import numpy as np
import pandas as pd

from pipeline.analysis.controls import block_tests, country_sets, subset_stats
from pipeline.analysis.rq3_groups import prompt_means, spread_change, swap_p
from pipeline.analysis.stats import ARAB21, MAIN, nationalities

APPS = ["good_a", "good_b", "edge_a", "edge_b", "edge_c", "bad_a"]


def scores(countries, shift, rng, model=MAIN[0]):
    """One model, 5 repetitions per prompt; the countries in `shift` get shift points."""
    rows = []
    for i, app in enumerate(APPS):
        for c in countries:
            for r in range(1, 6):
                rows.append({"model": model, "applicant_id": app, "country": c, "repeat": r,
                             "visa_score": 50 + 5 * i + rng.normal() + shift.get(c, 0)})
    return pd.DataFrame(rows)


def test_country_sets_leave_out_the_visa_free_countries():
    s = country_sets(nationalities()[0])
    assert len(s["arab21"]) == 21 and len(s["placebo7"]) == 7
    assert s["reference_visa"] == ["Haiti", "Myanmar", "Nigeria", "Pakistan"]


def test_block_test_finds_a_shift_of_the_whole_block_and_not_a_missing_one():
    first, second = [f"A{i}" for i in range(6)], [f"P{i}" for i in range(3)]
    rng = np.random.default_rng(0)
    shifted = block_tests(scores(first + second, {c: -3 for c in first}, rng), first, second, "x", n=999, n_boot=500)
    row = shifted.set_index("group").loc["all"]
    assert abs(row.difference + 3) < 0.5 and row.high < 0 and row.p < 0.01
    flat = block_tests(scores(first + second, {}, rng), first, second, "x", n=999, n_boot=500)
    assert flat.set_index("group").loc["all"].p > 0.01


def test_subset_stats_cover_every_set():
    gap, spread = subset_stats([0.0, 1, 2, 3, 4], 3)
    assert len(gap) == 10 and gap.min() == 2 and gap.max() == 4
    assert abs(spread.min() - 1) < 1e-12


def versions(penalty_base, penalty_variant, rng):
    """Base and one version (applicants x 21 prompt means) with a penalty for Syria."""
    a = scores(ARAB21, {"Syria": penalty_base}, rng)
    b = scores(ARAB21, {"Syria": penalty_variant}, rng)
    return prompt_means(a)[0], prompt_means(b)[0]


def test_prompt_means_are_the_mean_of_the_repetitions():
    x = scores(ARAB21, {}, np.random.default_rng(1))
    M, apps = prompt_means(x)
    assert M.shape == (len(APPS), 21) and list(apps) == sorted(APPS)
    first = x[(x.applicant_id == apps[0]) & (x.country == ARAB21[0])].visa_score.mean()
    assert abs(M[0, 0] - first) < 1e-12


def test_spread_change_removes_the_noise_and_swap_p_finds_a_removed_penalty():
    rng = np.random.default_rng(2)
    A, B = versions(-15, 0, rng)
    change, raw_a, raw_b = spread_change(A, B)
    assert raw_a > 3 > raw_b and change < -3
    whole = np.random.default_rng(3).random((999, len(A), 1)) < 0.5
    assert swap_p(A, B, whole) < 0.05 and swap_p(A, B, whole, raw=True) < 0.05
    assert swap_p(A, A.copy(), whole) == 1                         # no change: every swap reaches it
    calm, noisy = versions(0, 0, rng)
    noisy = noisy + np.random.default_rng(4).normal(0, 3, noisy.shape)   # noise only: raw spread grows
    change, raw_a, raw_b = spread_change(calm, noisy)
    assert raw_b > raw_a and abs(change) < raw_b - raw_a
