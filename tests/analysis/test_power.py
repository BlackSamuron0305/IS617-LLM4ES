"""Size and power of the nationality tests (pipeline.analysis.power): the true spread, its bootstrap, the planted
effects and the tests run on simulated data."""
import numpy as np

from pipeline.analysis.power import (
    BAR_SPREAD,
    TOL,
    boot_true_spread,
    crossing,
    effects_for,
    inject,
    jt,
    run_tests,
    simulate,
)
from pipeline.analysis.rerun import chance_var, deviations, rich_minus_poor, true_spread
from pipeline.analysis.stats import spearman


def noisy(n=12, k=21, sd=1.0, effect=None, seed=0):
    rng = np.random.default_rng(seed)
    a = np.zeros(k) if effect is None else effect
    return deviations(rng.normal(50, 10, (n, 1)) + a + rng.normal(0, sd, (n, k)))


def test_bar_is_the_smallest_sd_of_21_values_five_apart():
    x = np.r_[-2.5, 2.5, np.zeros(19)]
    assert abs(x.std(ddof=1) - BAR_SPREAD) < 1e-12 and abs(BAR_SPREAD - 0.7906) < 1e-4


def test_true_spread_without_noise_is_the_spread():
    a = np.linspace(-1, 1, 21)
    D = deviations(np.tile(a, (8, 1)) + np.arange(8)[:, None])
    assert abs(true_spread(D) - a.std(ddof=1)) < 1e-12


def test_true_spread_is_the_anova_variance_component():
    D = noisy(effect=np.linspace(-1, 1, 21))
    n, k = D.shape
    e = D.mean(0)
    ms_nat = n * e.var(ddof=1)
    ms_res = ((D - e) ** 2).sum() / ((n - 1) * (k - 1))
    assert abs(true_spread(D) ** 2 - (ms_nat - ms_res) / n) < 1e-10


def test_chance_var_is_the_mean_over_shuffles():
    D = noisy(n=6, k=7, seed=3)
    rng = np.random.default_rng(1)
    P = np.argsort(rng.random((20000, 6, 7)), -1)
    shuffled = D[np.arange(6)[None, :, None], P].mean(1).var(-1, ddof=1)
    assert abs(shuffled.mean() / chance_var(D) - 1) < 0.02


def test_true_spread_is_about_unbiased_in_variance():
    a = np.random.default_rng(5).normal(0, 0.5, 21)
    est = np.array([true_spread(noisy(sd=2.0, effect=a, seed=s)) ** 2 for s in range(400)])
    assert abs(est.mean() / a.var(ddof=1) - 1) < 0.15


def test_bootstrap_without_repeats_gives_the_estimate_and_counts_repeats():
    D = noisy(effect=np.linspace(-1, 1, 21))
    n = len(D)
    assert abs(boot_true_spread(D, np.arange(n)[None])[0] - true_spread(D)) < 1e-12
    assert np.isnan(boot_true_spread(D, np.zeros((1, n), int))[0])          # one application n times


def test_inject_moves_by_the_effect_on_average_and_stays_in_range():
    rng = np.random.default_rng(2)
    Y = np.full((4000, 3, 2, 5), 50.0)
    a = np.array([[-1.5, 7.0]] * 4000)
    out = inject(Y, a, rng)
    assert abs((out[..., 0, :].mean() - 50) + 1.5) < 0.1 and abs(out[..., 1, :].mean() - 57) < 0.1
    assert (np.ptp(out, -1) == 0).all()                               # prompt level: repetitions move together
    assert set(np.unique(out)) <= {45.0, 50.0, 55.0, 60.0}
    top = inject(np.full((10, 2, 1, 5), 100.0), np.array([[5.0]] * 10), rng)
    assert top.max() == 100
    each = inject(np.full((2000, 3, 1, 5), 50.0), np.array([[-2.5]] * 2000), rng, level="answer")
    assert (np.ptp(each, -1) > 0).any() and abs(each.mean() - 47.5) < 0.1


def test_effects_for_the_scenarios():
    rng = np.random.default_rng(0)
    four = effects_for("four_down", 2.0, 50, 21, rng)
    assert ((four == -2).sum(1) == 4).all() and ((four == 0).sum(1) == 17).all()
    w = np.r_[[1] * 4, [2] * 12, [3] * 5]
    wl = effects_for("wealth", 3.0, 2, 21, rng, w)
    assert (rich_minus_poor(wl, w) == 3).all()
    nrm = effects_for("normal", 1.0, 2000, 21, rng)
    assert np.allclose(nrm.mean(1), 0) and abs(nrm.std(1, ddof=1).mean() - 1) < 0.05


def test_rank_tests_follow_the_order():
    w = np.array([1, 1, 2, 2, 3, 3])
    up = np.array([0.0, 0.1, 0.2, 0.3, 0.4, 0.5])
    assert abs(spearman(up, w)[0] - 0.9562) < 1e-3 and spearman(-up, w)[0] < 0
    assert jt(up, w) == 12 and jt(-up, w) == 0 and jt(np.zeros(6), w) == 6
    assert np.isnan(spearman(np.zeros(6), w)[0])


def test_tests_find_a_planted_effect_and_not_a_missing_one():
    rng = np.random.default_rng(4)
    w = np.r_[[1] * 4, [2] * 12, [3] * 5]
    P = np.argsort(rng.random((199, 15, 21)), -1)
    a = effects_for("wealth", 4.0, 1, 21, rng, w)[0]
    planted = np.stack([noisy(n=15, sd=2.0, effect=a, seed=s) for s in range(20)])
    null = np.stack([noisy(n=15, sd=2.0, seed=100 + s) for s in range(20)])
    which = ["spread", "gap", "rho", "jt", "contrast"]
    p1, p0 = run_tests(planted, P, which, w), run_tests(null, P, which, w)
    for t in which:
        assert (p1[t] <= 0.05).mean() >= 0.9, t
        assert (p0[t] <= 0.05).mean() <= 0.25, t


def test_single_nationality_p_is_the_max_over_the_21_and_the_smallest_among_the_shifted():
    rng = np.random.default_rng(5)
    D = np.stack([noisy(n=8, seed=s) for s in range(3)])
    D[:, :, 2] -= 3.0
    perms = np.argsort(rng.random((99, 8, 21)), -1)
    affected = np.zeros((3, 21), bool)
    affected[:, [2, 7]] = True
    single = run_tests(D, perms, ["single"], affected=affected)["single"]
    e = D.mean(1)
    mx = np.abs(np.stack([d[np.arange(8)[None, :, None], perms].mean(1) for d in D])).max(-1)     # sims x 99
    p = [[(np.sum(mx[s] >= abs(e[s, c]) - TOL) + 1) / 100 for c in (2, 7)] for s in range(3)]
    assert np.array_equal(single, np.min(p, 1)) and (single < 0.05).all()


def test_simulate_keeps_the_null_level():
    rng = np.random.default_rng(7)
    Y = np.round(rng.normal(70, 8, (15, 21, 5)) / 5) * 5
    r = simulate(Y, "four_down", 0.0, 200, 99, rng)
    assert (r["spread"] <= 0.05).mean() < 0.1 and (r["true_gap"] == 0).all()


def test_crossing_interpolates():
    assert crossing([0, 1, 2], [0.1, 0.6, 1.0]) == 1.5
    assert np.isnan(crossing([0, 1], [0.1, 0.2]))
