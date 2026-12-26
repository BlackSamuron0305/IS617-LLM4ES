"""pipeline.analysis.controls: a shift of a whole set of nationalities is found, a missing one is not."""
import numpy as np
from made_up import answers

from pipeline.analysis.controls import ALL35, OTHER_POOR, against_controls, other_poor_countries
from pipeline.analysis.stats import ARAB21, CONFLICT4, CONTROLS7, MAIN, NATIONALITIES, POOR4, QWEN, holm


def test_the_sets():
    assert len(ARAB21) == 21 and len(CONTROLS7) == 7 and CONFLICT4 == ["Haiti", "Myanmar", "Nigeria", "Pakistan"]
    assert len(ALL35) == 35 and set(ALL35) == set(NATIONALITIES.index)
    assert not set(OTHER_POOR) & set(ARAB21) and (NATIONALITIES.visa_required[OTHER_POOR] == "yes").all()


def shifted(countries, points, seed):
    """All 35 nationalities; those given lie `points` off on Qwen3's borderline applications."""
    return answers(np.random.default_rng(seed), {QWEN: np.where(np.isin(ALL35, countries), points, 0.0)},
                   countries=ALL35)


def test_a_shift_of_all_21_is_found():
    t = against_controls(shifted(ARAB21, -3, 0)).set_index(["comparison", "model", "group"])
    hit = t.loc[("the 21 minus the controls", QWEN, "borderline")]
    assert abs(hit.difference + 3) < 0.6 and hit.high < 0 and hit.p_holm < 0.01
    others = t.drop([("the 21 minus the controls", QWEN, g) for g in ("borderline", "all")])
    assert (others.p_holm.dropna() > 0.05).all()
    for _, x in t.drop("all", level="group").groupby("comparison"):      # one family per comparison: the nine cells
        assert len(x) == 9 and np.allclose(x.p_holm, holm(x.p))


def test_other_poor_countries_tell_poor_from_arab():
    a = other_poor_countries(shifted([*POOR4, *OTHER_POOR], -3, 1))
    t = a[a.group == "borderline"].set_index(["model", "comparison"]).loc[QWEN]
    assert t.p_holm["poor four minus Gulf five"] < 0.01 and t.p_holm["the other six minus Gulf five"] < 0.01
    assert t.p_holm["poor four minus the other six"] > 0.05
    assert len(a) == 3 * 3 * len(MAIN)
    for _, x in a.groupby("group"):                   # one family per group: three comparisons for each of three models
        assert len(x) == 9 and np.allclose(x.p_holm, holm(x.p))
