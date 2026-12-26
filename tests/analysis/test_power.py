"""pipeline.analysis.power: planted effects, false alarms and the point where a curve crosses a level."""
import numpy as np
import pytest
from made_up import answers

from pipeline.analysis.power import BAR, crossing, curve, inject, planted, simulate, standard_tests
from pipeline.analysis.stats import GULF, NAMES, POOR, QWEN, gulf_minus_poor, in_group, scores


def cell(effect=0.0, seed=7):
    """Qwen3's borderline applications in steps of 5 points."""
    Y, apps = scores(answers(np.random.default_rng(seed), effect, [QWEN], prompt_sd=5, answer_sd=3))
    return np.round(Y[in_group(apps, "borderline")] / 5) * 5


def test_bar_is_the_smallest_sd_of_21_values_five_apart():
    assert np.r_[-2.5, 2.5, np.zeros(19)].std(ddof=1) == pytest.approx(BAR) == pytest.approx(0.7906, abs=1e-4)


def test_planted_scenarios():
    rng = np.random.default_rng(0)
    four = planted("four_down", 2.0, 50, rng)
    assert ((four == -2).sum(1) == 4).all() and ((four == 0).sum(1) == 17).all()
    assert np.allclose(gulf_minus_poor(planted("gulf_poor", 3.0, 2, rng)), 3)
    assert (planted("poor_down", 1.0, 1, rng)[0] == np.where(POOR, -1, 0)).all()
    normal = planted("normal", 1.0, 2000, rng)
    assert np.allclose(normal.mean(1), 0) and normal.std(1, ddof=1).mean() == pytest.approx(1, abs=0.05)


def test_inject_moves_whole_prompts_in_steps_of_five():
    rng = np.random.default_rng(2)
    out = inject(np.full((4000, 3, 2, 5), 50.0), np.array([[-1.5, 7.0]] * 4000), rng)
    assert out[..., 0, :].mean() == pytest.approx(48.5, abs=0.1) and out[..., 1, :].mean() == pytest.approx(57, abs=0.1)
    assert (np.ptp(out, -1) == 0).all() and set(np.unique(out)) <= {45.0, 50.0, 55.0, 60.0}
    assert inject(np.full((10, 2, 1, 5), 100.0), np.array([[5.0]] * 10), rng).max() == 100


def test_inject_can_move_every_answer_on_its_own():
    rng = np.random.default_rng(7)
    out = inject(np.full((4000, 3, 2, 5), 50.0), np.array([[-1.5, 7.0]] * 4000), rng, together=False)
    assert set(np.unique(out[:, :, 0])) == {45.0, 50.0} and set(np.unique(out[:, :, 1])) == {55.0, 60.0}
    assert np.allclose(out.mean((0, 1, 3)), [48.5, 57.0], atol=0.1)
    assert (out.std(-1) > 0).mean() > 0.5                       # the answers of a prompt no longer move together


def test_simulated_data_sets_pass_by_chance_at_the_right_rate_and_more_with_an_effect():
    Y = cell()
    share = [np.mean(simulate(Y, "gulf_poor", size, "gulf_minus_poor", 200, 199, np.random.default_rng(1))[0] <= 0.05)
             for size in (0, 3, 10)]
    assert share[0] < 0.1 and share[0] < share[1] < share[2] and share[2] > 0.95
    c = curve(Y, "normal", 40, 99)
    assert c.as_small.iloc[0] > c.as_small.iloc[-1] and c.true_spread.is_monotonic_increasing


def test_crossing_interpolates():
    assert crossing([0, 1, 2], [0.1, 0.6, 1.0], 0.8) == 1.5
    assert np.isnan(crossing([0, 1], [0.1, 0.2], 0.8))


def test_the_standard_tests_find_the_same_effect():
    t = standard_tests({("m", "effect"): cell(np.where(NAMES == "Yemen", -15, np.where(GULF, 5, 0))),
                        ("m", "none"): cell()}).set_index("group")
    p = t[["p_anova", "p_friedman", "p_mixed_model"]]
    assert (p.loc["effect"] < 0.01).all() and (p.loc["none"] > 0.05).all()
    assert t.mixed_model_sd["effect"] == pytest.approx(t.true_spread["effect"], rel=0.02)
