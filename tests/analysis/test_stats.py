"""The building blocks of pipeline.analysis.stats. Every analysis uses these implementations."""
import numpy as np
import pandas as pd
import pytest
from made_up import answers

from pipeline.analysis import stats
from pipeline.analysis.stats import (
    ARAB21,
    GULF,
    GULF5,
    MIDDLE,
    POOR,
    POOR4,
    QWEN,
    SEED,
    boot_rows,
    both_runs,
    chance_var,
    corrected_for_all,
    deviations,
    difference_test,
    holm,
    holm_cells,
    interval,
    kind_of,
    load,
    matrix,
    null_effects,
    permuted,
    prompt_dev,
    pval,
    scores,
    shuffles,
    spearman,
    spread_change,
    true_spread,
)


def noisy(n=12, k=21, sd=1.0, effect=0.0, seed=0):
    """Deviations of n applications: k effects and noise."""
    rng = np.random.default_rng(seed)
    return deviations(rng.normal(50, 10, (n, 1)) + effect + rng.normal(0, sd, (n, k)))


def test_holm_keeps_order_and_caps_at_one():
    p = pd.Series({"a": 0.04, "b": 0.01, "c": 0.5})
    assert holm(p).round(6).to_dict() == {"a": 0.08, "b": 0.03, "c": 0.5}


def test_holm_matches_hand_computation():
    assert holm([0.01, 0.04, 0.03]).round(4).tolist() == [0.03, 0.06, 0.06]


def test_holm_cells_is_one_family_and_leaves_the_overlapping_group_out():
    df = pd.DataFrame({"group": ["good", "borderline", "bad", "all"] * 3,
                       "p": [0.01, 0.02, 0.5, 0.001, 0.04, 0.3, 0.2, 0.0001, 0.003, 0.6, 0.9, 0.002]})
    h, cells = holm_cells(df, "p"), df.group != "all"
    assert h[~cells].isna().all() and np.allclose(h[cells], holm(df.p[cells]))
    assert np.isclose(h[8], 0.003 * 9)                                 # nine tests, not three per group


def test_holm_leaves_missing_values_out_of_the_family():
    h = holm([0.01, np.nan, 0.04])
    assert np.isnan(h[1]) and h.round(6).tolist()[::2] == [0.02, 0.04]      # two tests, not three


def test_spearman_keeps_ties_and_skips_constant_rows():
    ranks = [1, 1, 2, 3]
    r = spearman(np.array([[0.1, 0.1 + 1e-15, 0.2, 0.3], [0.5, 0.5, 0.5, 0.5]]), ranks)
    assert abs(r[0] - 1.0) < 1e-12          # float noise does not break the tie
    assert np.isnan(r[1])


def test_pval_counts_the_observed_value_and_reads_two_sided_as_absolute():
    assert pval([0.0, 1, 2, 3], 2) == 3 / 5                     # 2 and 3 reach it, plus the observed itself
    assert pval([0.0, 1, 2, 3], 2 + 1e-13) == 3 / 5             # within the tolerance
    assert pval([-3.0, 1, 2], -2.5) == 3 / 4
    assert pval([-3.0, 1, 2], -2.5, two_sided=True) == 2 / 4     # only |-3| reaches |-2.5|
    assert np.isnan(pval([0.0, 1], np.nan))
    assert pval([0.0, 1], 1.0 + 1e-10) == 1 / 3 and pval([0.0, 1], 1.0 + 1e-10, tol=1e-9) == 2 / 3


def test_pval_leaves_undefined_shuffles_out():
    nan = np.nan
    assert pval([nan] * 9 + [0.0], 1.0) == 1 / 2                    # one defined shuffle, not ten
    assert pval([nan, 2.0, 0.0], 1.0) == pval([2.0, 0.0], 1.0) == 2 / 3
    assert np.array_equal(pval([[nan, 2.0, 0.0], [1.0, 2.0, 0.0]], [1.0, 1.0]), [2 / 3, 3 / 4])
    assert pval([nan, nan], 1.0) == 1.0                              # no defined shuffle: no evidence


def test_pval_per_row_and_per_entry_match_one_at_a_time():
    rng = np.random.default_rng(0)
    null, obs = rng.normal(size=(5, 200)), rng.normal(size=5)
    assert np.array_equal(pval(null, obs), [pval(null[i], obs[i]) for i in range(5)])
    assert np.array_equal(pval(null[0], obs), [pval(null[0], o) for o in obs])
    assert np.array_equal(pval(null, obs, two_sided=True), [pval(null[i], obs[i], True) for i in range(5)])


def test_corrected_for_all_compares_with_the_largest_effect():
    en = np.random.default_rng(1).normal(size=(999, 4))
    e = np.array([3.5, -3.5, 2.0, 0.0])
    p, largest = corrected_for_all(e, en), np.abs(en).max(1)
    assert np.allclose(p, [(np.sum(largest >= abs(x) - 1e-12) + 1) / 1000 for x in e])
    assert p[0] == p[1] < 0.05 < p[2] < p[3] == 1               # the sign does not matter; 2.0 alone would pass at .05


def test_shuffles_are_orders_drawn_like_argsort():
    P = shuffles(np.random.default_rng(2), 50, 4, 7)
    assert P.shape == (50, 4, 7) and (np.sort(P, -1) == np.arange(7)).all()
    assert np.array_equal(P, np.argsort(np.random.default_rng(2).random((50, 4, 7)), -1))
    D = np.arange(28.0).reshape(4, 7)
    Dn = permuted(D, P)
    assert Dn.shape == (50, 4, 7) and all(Dn[s, i, j] == D[i, P[s, i, j]] for s in (0, 49) for i in range(4)
                                          for j in range(7))
    assert np.array_equal(np.sort(Dn, -1), np.broadcast_to(D, Dn.shape))   # each application keeps its values


def test_boot_rows_from_a_seed_or_a_running_generator():
    assert np.array_equal(boot_rows(5, 3), np.random.default_rng(SEED).integers(0, 5, (3, 5)))
    g, h = np.random.default_rng(3), np.random.default_rng(3)
    h.random(4)
    g.random(4)
    assert np.array_equal(boot_rows(6, 2, g), h.integers(0, 6, (2, 6)))    # drawn where the generator stands


def test_interval_holds_the_middle_95_percent():
    b = np.arange(1001)
    assert np.allclose(interval(b), [25, 975])
    assert np.allclose(interval(np.column_stack([b, 2 * b])), [[25, 50], [975, 1950]])      # one interval per column


def test_the_21_and_the_groups():
    assert len(ARAB21) == 21 and ARAB21 == sorted(ARAB21)
    assert GULF5 == ["Bahrain", "Kuwait", "Oman", "Qatar", "Saudi Arabia"]
    assert POOR4 == ["Somalia", "Sudan", "Syria", "Yemen"]
    assert MIDDLE.sum() == 12 and not (GULF & POOR).any()
    assert [kind_of(i) for i in ("good_x", "edge_funds_just_below", "bad_sis_alert")] == ["good", "borderline", "bad"]


def test_load_keeps_the_readable_answers_of_the_main_models_and_the_21(tmp_path, monkeypatch):
    kept = {"model": QWEN, "applicant_id": "edge_1", "country": "Yemen", "status": "ok", "visa_score": 70}
    left_out = [{"status": "unreadable"}, {"status": "too_long"}, {"visa_score": None}, {"model": "qwen3-8b"},
                {"country": "Haiti"}]
    (tmp_path / "run2").mkdir()
    pd.DataFrame([kept, *({**kept, **x} for x in left_out)]).to_csv(tmp_path / "run2" / "answers.csv", index=False)
    monkeypatch.setattr(stats, "PROCESSED", tmp_path)
    a = load("run2")
    assert a.index.tolist() == [0] and a.group.tolist() == ["borderline"]
    assert load("run2", ["Haiti"]).index.tolist() == [5]


def test_scores_and_matrix_keep_the_order():
    a = answers(np.random.default_rng(0), models=[QWEN])
    a = a.drop(a.index[7])                                              # one answer is missing
    (Y, apps), (M, same) = scores(a), matrix(a)
    assert Y.shape == (14, 21, 5) and np.isnan(Y).sum() == 1 and list(apps) == list(same) == sorted(apps)
    x = a[(a.applicant_id == apps[3]) & (a.country == ARAB21[4])]
    assert np.allclose(Y[3, 4], x.sort_values("repeat").visa_score) and np.isclose(M[3, 4], x.visa_score.mean())


def test_both_runs_puts_the_answers_side_by_side_and_stops_at_other_applications():
    rng = np.random.default_rng(4)
    a, b = answers(rng), answers(rng)
    c = both_runs(a, b)[QWEN, "borderline"]
    assert c["both"].shape == (8, 21, 10) and np.array_equal(c["both"][..., 5:], c["run3"])
    with pytest.raises(ValueError, match="differ in their applications"):
        both_runs(a, b.replace({"applicant_id": {"edge_0": "edge_new"}}))


def test_repeated_answers_do_not_count_as_new_prompts():
    """Noise that belongs to a prompt and comes back in both runs must not shrink with the ten answers."""
    rng = np.random.default_rng(2)
    a = answers(rng, prompt_sd=3, answer_sd=0)
    b = a.assign(visa_score=a.visa_score + rng.normal(0, 0.01, len(a)))
    c = both_runs(a, b)[QWEN, "borderline"]
    one, both = (null_effects(prompt_dev(c[r]), 400, np.random.default_rng(0)).std() for r in ("run2", "both"))
    assert both == pytest.approx(one, rel=0.01)


def test_chance_var_is_the_mean_over_shuffles():
    D = noisy(n=6, k=7)
    shuffled = null_effects(D, 20_000, np.random.default_rng(1)).var(1, ddof=1)
    assert shuffled.mean() == pytest.approx(chance_var(D), rel=0.02)


def test_true_spread_is_the_anova_variance_component():
    a = np.linspace(-1, 1, 21)
    assert true_spread(np.tile(a, (8, 1))) == pytest.approx(a.std(ddof=1))                      # no noise
    D = noisy(effect=a)
    n, k = D.shape
    between, rest = n * D.mean(0).var(ddof=1), ((D - D.mean(0)) ** 2).sum() / ((n - 1) * (k - 1))
    assert true_spread(D) ** 2 == pytest.approx((between - rest) / n)
    found = [true_spread(noisy(sd=2.0, effect=2 * a, seed=s)) ** 2 for s in range(400)]
    assert np.mean(found) == pytest.approx((2 * a).var(ddof=1), rel=0.1)                       # right on average


def test_spread_change_does_not_take_noise_for_an_effect():
    calm, noise = noisy(n=30, sd=1), noisy(n=30, sd=4, seed=1)
    change, raw_calm, raw_noise = spread_change(calm, noise)
    assert raw_noise > 2 * raw_calm and abs(change) < raw_noise - raw_calm


def test_difference_test_finds_a_planted_gap_only():
    found = difference_test(noisy(effect=np.where(POOR, -2.0, 0.0)), GULF, POOR, 999)
    assert found["value"] == pytest.approx(2, abs=0.8) and found["low"] < found["value"] < found["high"]
    assert found["p"] == 0.001 and difference_test(noisy(), GULF, POOR, 999)["p"] > 0.05
    assert difference_test(noisy(effect=np.where(POOR, 2.0, 0.0)), GULF, POOR, 999)["p"] > 0.95    # one-sided
