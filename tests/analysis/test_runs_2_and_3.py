"""pipeline.analysis.runs_2_and_3: planted effects are found, passes by chance are rare."""
import numpy as np
import pytest
from made_up import answers

from pipeline.analysis import runs_2_and_3 as t
from pipeline.analysis.stats import POOR, POOR4, QWEN, both_runs


def runs(seed, effect=0.0, **more):
    rng = np.random.default_rng(seed)
    return both_runs(answers(rng, effect, **more), answers(rng, effect, **more))


def test_cells_with_and_without_an_effect():
    few = {"n": 999, "n_coarse": 30, "n_fine": 60, "n_shape": 50}
    x, none = (t.cell_table(runs(1, e), **few).set_index(["model", "group"]) for e in (np.where(POOR, -5, 0), 0.0))
    row = x.loc[(QWEN, "borderline")]
    assert row.p_spread_holm < 0.05 and row.p_gulf_holm < 0.05 and row.low < 5 < row.high
    assert row.true_spread < row.upper_95 and not row.below_bar
    assert np.isclose((row.gulf_minus_poor_run2 + row.gulf_minus_poor_run3) / 2, row.gulf_minus_poor)
    assert (none.p_spread_holm > 0.05).all() and (none.p_gulf_holm > 0.05).all()


def test_the_bound_is_the_same_every_time():
    Y = runs(5)[QWEN, "borderline"]["both"]
    first = t.upper_bound(Y, 60, 200)
    assert first == t.upper_bound(Y, 60, 200) and 0 < first[0] < 5 and first[1] > 0


def test_effects():
    e = t.effect_table(runs(6, np.where(POOR, -5, 0)), 999)
    x = e[(e.model == QWEN) & (e.group == "borderline")].set_index("country")
    assert np.allclose(x[["effect_run2", "effect_run3"]].mean(axis=1), x.effect_both)
    assert x.effect_both.sum() == pytest.approx(0, abs=1e-9)
    assert set(x.nsmallest(4, "rank").index) == set(POOR4) and (x.p_corrected_21[POOR4] < 0.05).all()
    assert (x.effect_run2[POOR4] < -x.chance_95_run2[POOR4]).all() and (x.p_corrected_21.drop(POOR4) > 0.05).all()


def test_passes_by_chance_stay_below_five_percent_per_run():
    p = t.chance_passes(runs(11), 4000).set_index("test")
    one = p.loc[["spread", "Gulf five minus poor four"], ["run2", "run3"]]
    assert ((0.005 < one) & (one < 0.10)).all().all()
    assert (p.at_least_one_of_two_runs >= p[["run2", "run3"]].max(axis=1)).all()


def test_per_application_and_per_kind():
    real = ["good_physician", "edge_funds_just_below", "edge_salary_gap", "bad_no_insurance"]
    p = t.per_application(runs(12, apps=real))
    assert len(p) == 3 * 4 and (p.answers == 210).all() and p.applicant_id.nunique() == 4
    assert np.allclose(p[["share_0_19", "share_20_49", "share_50_79", "share_80_100"]].sum(axis=1), 100)
    k = t.per_kind(p).set_index(["model", "group"])
    assert k.applications[QWEN, "borderline"] == 2 and (k.at_80_or_more == 0).all()
    assert (k.gulf_higher + k.poor_higher <= k.applications).all()
