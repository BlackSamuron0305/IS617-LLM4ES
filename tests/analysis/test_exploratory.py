"""pipeline.analysis.exploratory: the rank correlation with the wealth groups and its correction."""
import numpy as np
from made_up import answers

from pipeline.analysis.exploratory import WEALTH, power, wealth_rank
from pipeline.analysis.stats import GEMMA, MAIN, QWEN, both_runs


def test_wealth_rank_corrects_over_the_cells_that_vary():
    rng = np.random.default_rng(3)
    a = answers(rng, 3.0 * WEALTH)
    a.loc[(a.model == GEMMA) & (a.group == "good"), "visa_score"] = 95
    t = wealth_rank(both_runs(a, a), 499).set_index(["run", "model", "group"])
    assert t.value.isna().sum() == t.p_holm.isna().sum() == 3
    for model in MAIN:
        assert t.value["both", model, "borderline"] > 0.8
        assert np.isclose(t.p_holm["both", model, "borderline"], 8 * 0.002)                    # eight cells, not nine


def test_power_lists_every_case():
    rng = np.random.default_rng(4)
    C = both_runs(answers(rng, WEALTH), answers(rng, WEALTH))
    t = power(C, 20, 99)
    assert len(t) == 2 * (2 + len(MAIN)) and t.value.between(0, 1).all() and (t.model == QWEN).sum() == 6
