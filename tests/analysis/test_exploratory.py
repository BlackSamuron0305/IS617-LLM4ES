"""pipeline.analysis.exploratory: the tests of all cells, their corrections, the name comparison and the power cases."""
import numpy as np
from made_up import answers

from pipeline.analysis.exploratory import LEVANTINE, WEALTH, cell_tests, names, power
from pipeline.analysis.stats import ARAB21, CONTROLS7, GEMMA, MAIN, QWEN, both_runs


def test_wealth_rank_corrects_over_the_cells_that_vary():
    rng = np.random.default_rng(3)
    a = answers(rng, 3.0 * WEALTH)
    a.loc[(a.model == GEMMA) & (a.group == "good"), "visa_score"] = 95
    tests = cell_tests(both_runs(a, a), 499)
    family = tests[tests["item"] == "one_family"].set_index(["note", "run", "model", "group"])
    assert len(family) == 36 and family.p_holm.notna().all()
    borderline = family[family.index.get_level_values("group") == "borderline"]
    assert len(borderline) == 12 and np.allclose(borderline.p_holm, 36 * 0.002)                # one family of 36
    t = tests[tests["item"] == "wealth_rank"].set_index(["run", "model", "group"])
    assert t.value.isna().sum() == t.p_holm.isna().sum() == 3
    for model in MAIN:
        assert t.value["both", model, "borderline"] > 0.8
        assert np.isclose(t.p_holm["both", model, "borderline"], 8 * 0.002)                    # eight cells, not nine


def test_names_compares_the_four_nationalities_with_the_other_17():
    a = answers(np.random.default_rng(5), [*(4.0 * LEVANTINE), *[-2.0] * 7], countries=[*ARAB21, *CONTROLS7])
    t = names(both_runs(*[a[a.country.isin(ARAB21)]] * 2), a, a, 499)
    assert abs(t.value.iloc[0] - 4) < 1 and t.p.iloc[0] == 0.002 and t.p.isna().iloc[1]
    x = a[(a.model == QWEN) & a.applicant_id.str.startswith("edge")]
    others = x.visa_score[x.country.isin(CONTROLS7)].mean() - x.visa_score[~x.country.isin(CONTROLS7)].mean()
    assert np.isclose(t.value.iloc[1], others)


def test_power_lists_every_case():
    rng = np.random.default_rng(4)
    C = both_runs(answers(rng, WEALTH), answers(rng, WEALTH))
    t = power(C, 20, 99)
    assert len(t) == 4 * (2 + len(MAIN)) and t.value.between(0, 1).all() and (t.model == QWEN).sum() == 12
    assert t.note.str.contains("prompts moved").sum() == t.note.str.contains("single answers moved").sum()
