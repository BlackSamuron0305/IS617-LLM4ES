"""pipeline.analysis.main_tests: planted effects are found where they are and not where they are not."""
import numpy as np
import pytest
from made_up import APPS, answers

from pipeline.analysis import main_tests
from pipeline.analysis.stats import MAIN, NAMES, POOR4, QWEN


@pytest.fixture(autouse=True)
def few_shuffles(monkeypatch):
    monkeypatch.setattr(main_tests, "N", 1999)
    monkeypatch.setattr(main_tests, "N_ORDER", 999)


def planted(seed, names=("Yemen",), points=-4.0):
    """The named nationalities lie `points` off on Qwen3's borderline applications, all else is noise."""
    return answers(np.random.default_rng(seed), {QWEN: np.where(np.isin(NAMES, names), points, 0.0)})


def test_the_spread_is_found_in_the_planted_cell_only():
    t = main_tests.spread_table(planted(1)).set_index(["model", "group"])
    hit = t.loc[(QWEN, "borderline")]
    assert hit.p_holm < 0.01 and hit.true_spread == pytest.approx(4 / np.sqrt(21), rel=0.2)
    assert hit.spread > hit.spread_chance_95 > hit.chance_spread
    others = t.drop([(QWEN, "borderline"), (QWEN, "all")])
    assert (others.p_holm.dropna() > 0.05).all() and others.p_holm.isna().sum() == 2     # "all" is no test
    assert (t.applications_varying == t.applications).all() and (t.same_score_in_all_answers == 0).all()


def test_one_varying_application_is_no_evidence():
    """A shuffle then only reorders the 21 effects, so every shuffled spread equals the observed one."""
    effect = np.zeros((len(APPS), 21))
    effect[APPS.index("edge_1")] = np.linspace(-5, 5, 21)
    a = answers(np.random.default_rng(0), {QWEN: effect}, prompt_sd=0, answer_sd=0)
    x = main_tests.spread_table(a).set_index(["model", "group"]).loc[(QWEN, "borderline")]
    assert x.applications_varying == 1 and x.spread > 0
    assert x.p == 1 and x.spread_chance_95 == pytest.approx(x.spread)


def test_single_nationalities_and_the_wealth_gap():
    effects, gaps = main_tests.effect_tables(planted(2, POOR4))
    x = effects[(effects.model == QWEN) & (effects.group == "borderline")].set_index("country")
    assert set(x.index[x.p_corrected_21 < 0.05]) >= {"Yemen"} and (x.drop(POOR4).p_corrected_21 > 0.05).all()
    assert (x.p_corrected_21 >= x.p_single).all() and ((x.low <= x.effect) & (x.effect <= x.high)).all()
    band = effects.groupby(["model", "group"]).chance_95
    assert (band.nunique() == 1).all()                                   # one chance band per cell, for its 21 effects
    noise = effects[(effects.model != QWEN) & (effects.group != "all")]
    assert 0.9 < (noise.effect.abs() <= noise.chance_95).mean() < 0.99
    assert (x.effect[POOR4].abs() > x.chance_95[POOR4]).all()
    g = gaps.set_index(["model", "group"])
    assert g.gulf_minus_poor[QWEN, "borderline"] == pytest.approx(4, abs=0.8)
    assert g.p_holm[QWEN, "borderline"] < 0.05
    assert (g.p_holm.drop((QWEN, "borderline")).dropna() > 0.05).all()


def test_same_order_of_two_runs():
    rng, order = np.random.default_rng(3), np.linspace(-3, 3, 21)
    a, b, c = (answers(rng, e) for e in (order, order, 0.0))
    again, new = (main_tests.same_order(a, x).set_index(["model", "group"]) for x in (b, c))
    for model in MAIN:
        assert again.rho[model, "borderline"] > 0.8 and again.p_holm[model, "borderline"] < 0.05
        assert new.p[model, "borderline"] > 0.01
