"""pipeline.analysis.sentence_check: a sentence that removes an effect is found, one that does nothing is not."""
import numpy as np
import pytest
from made_up import answers

from pipeline.analysis import sentence_check
from pipeline.analysis.stats import (
    GULF,
    POOR,
    QWEN,
    SENTENCES,
    deviations,
    gulf_minus_poor,
    holm,
    prompt_dev,
    scores,
    spread_change,
    true_spread,
)

APPS = [f"edge_{i:02d}" for i in range(20)]
EFFECT = np.where(POOR, -4.0, np.where(GULF, 3.0, 0.0))


def cell(rng, effect):
    return scores(answers(rng, effect, [QWEN], APPS))[0]


def test_a_removed_effect_is_found():
    rng = np.random.default_rng(6)
    arms = dict(zip(SENTENCES, (cell(rng, e) for e in (0 * EFFECT, EFFECT, EFFECT, EFFECT / 4))))
    t = sentence_check.tests(cell(rng, EFFECT), cell(rng, EFFECT), arms, 999).set_index(["statistic", "sentence"])
    for statistic in ("true spread", "Gulf five minus poor four"):
        x = t.loc[statistic]
        assert x.p_holm["regulation_rule"] < 0.01 and x.p_holm["fairness_last"] < 0.05
        assert (x.p[["info_rule", "fairness_first"]] > 0.05).all()
        assert len(x) == 4 and np.allclose(x.p_holm, holm(x.p))     # one family per statistic: the four sentences
        assert x.low["regulation_rule"] < x.change["regulation_rule"] < x.high["regulation_rule"] < 0


def test_the_gap_under_each_sentence():
    rng = np.random.default_rng(1)
    t = sentence_check.gap(cell(rng, EFFECT), {"a": cell(rng, EFFECT), "b": cell(rng, 0.0)}, 999).set_index("sentence")
    assert abs(t.gulf_minus_poor["a"] - 7) < 1 and t.p["a"] == 0.001 and t.p["b"] > 0.05
    assert t.change_high["b"] < 0 < t.change_high["a"]
    assert np.isclose(t.gulf_minus_poor["mean of the four"], t.gulf_minus_poor[["a", "b"]].mean())


def test_swapped_change_equals_one_swap_after_the_other():
    rng = np.random.default_rng(7)
    A, B, swap = rng.normal(80, 4, (2, 8, 21)), rng.normal(80, 4, (2, 8, 21)), rng.random((40, 8)) < 0.5
    slow = [[spread_change(np.where(s[:, None], b, a), np.where(s[:, None], a, b))[0] for s in swap]
            for a, b in zip(A, B)]
    assert np.allclose(sentence_check.swapped_change(A, B, swap), slow)


def test_bootstrap_without_repeats_gives_the_estimate():
    D = prompt_dev(cell(np.random.default_rng(8), EFFECT))
    assert np.isclose(sentence_check.boot_true_spread(D, np.arange(len(D))[None])[0], true_spread(D))


def test_the_gap_under_swaps_is_the_gap_counted_one_swap_at_a_time():
    rng = np.random.default_rng(9)
    X, Z, swap = rng.normal(size=(3, 6, 21)), rng.normal(size=(3, 6, 21)), rng.random((7, 6)) < 0.5
    gap = lambda M: gulf_minus_poor(deviations(M).mean(-2))
    obs, null = sentence_check.swapped_gap(X, Z, swap)
    slow = [[gap(np.where(s[:, None], x, z)) - gap(np.where(s[:, None], z, x)) for s in swap] for x, z in zip(X, Z)]
    assert np.allclose(obs, gap(Z) - gap(X)) and np.allclose(null, slow)


@pytest.mark.parametrize("statistic, size", [("true spread", 2.0), ("Gulf five minus poor four", 5.0)])
def test_power_rises_with_the_reduction(statistic, size):
    rng = np.random.default_rng(8)
    t = sentence_check.power(cell(rng, 0.0), cell(rng, 0.0), {"x": size}, statistic, n_sim=100, n_swap=99)
    t = t.set_index("ratio")
    found = t["found_at_.05"]
    assert found[1.0] <= 0.15 and found[0.0] >= 0.9 and (t["found_at_.05/4"] <= found).all()
