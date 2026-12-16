"""The shared building blocks in pipeline.analysis.stats: permutation p, Holm, Spearman, shuffles, max-|z| and the
bootstrap rows. Every analysis module uses these one implementations, so their exact values matter."""
import numpy as np
import pandas as pd

from pipeline.analysis.stats import (
    ARAB21,
    SEED,
    boot_rows,
    holm,
    kind_of,
    max_z,
    permuted,
    pval,
    shuffles,
    spearman,
)


def test_holm_keeps_order_and_caps_at_one():
    p = pd.Series({"a": 0.04, "b": 0.01, "c": 0.5})
    assert holm(p).round(6).to_dict() == {"a": 0.08, "b": 0.03, "c": 0.5}


def test_holm_matches_hand_computation():
    assert holm([0.01, 0.04, 0.03]).round(4).tolist() == [0.03, 0.06, 0.06]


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


def test_max_z_is_the_largest_standardised_effect_per_shuffle():
    rng = np.random.default_rng(1)
    en = rng.normal(size=(999, 4)) * [1.0, 2.0, 0.5, 0.0]       # the last effect never varies
    e = np.array([3.0, 3.0, 0.1, 5.0])
    z, m, p = max_z(e, en)
    sd = en.std(0)
    assert np.allclose(z[:3], e[:3] / sd[:3]) and z[3] == 0
    assert np.allclose(m, np.abs(en[:, :3] / sd[:3]).max(1))
    assert np.array_equal(p, [(np.sum(m >= abs(v) - 1e-12) + 1) / (len(m) + 1) for v in z])
    assert p[0] < 0.05 < p[1] < p[2] and p[3] == 1              # 3 is far out on the narrow scale, not the wide one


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


def test_the_21_and_the_groups_of_the_files():
    assert len(ARAB21) == 21 and ARAB21 == sorted(ARAB21) and "Syria" in ARAB21 and "Egypt" in ARAB21
    assert [kind_of(i) for i in ("good_x", "edge_funds_just_below", "bad_sis_alert")] == ["good", "borderline", "bad"]
