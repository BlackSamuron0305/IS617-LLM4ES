"""pipeline.analysis.run1_checks: the comparison at equal token length and the pattern on single applications."""
import numpy as np
import pandas as pd
from made_up import APPS, answers

from pipeline.analysis.run1_checks import equal_tokens, gap_by_version, pattern
from pipeline.analysis.shared_seed import token_groups
from pipeline.analysis.stats import GEMMA, GULF5, MAIN, POOR, POOR4, QWEN
from pipeline.analysis.token_lengths import matched, token_lengths


def test_equal_tokens_ignores_a_shift_of_whole_token_groups():
    E = np.where(POOR, -1.0, 0.0)
    for model in MAIN:
        pairs, shifted = matched(model, POOR4, GULF5), E.copy()
        for points, group in zip([3.0, -2.0, 7.0, 0.5], token_groups(token_lengths(model))):
            shifted[group] += points
        assert np.isclose(equal_tokens(E, pairs), 1) and np.isclose(equal_tokens(shifted, pairs), 1)
        assert np.allclose(equal_tokens(np.vstack([E, -E]), pairs), [1, -1])


def test_gap_by_version_finds_the_planted_gap():
    rng = np.random.default_rng(1)
    a = pd.concat([answers(rng, e).assign(variant=v) for v, e in [("base", np.where(POOR, -5, 0)), ("minimal", 0)]])
    t = gap_by_version(a, 499)
    x = t[(t.model == QWEN) & (t.group == "borderline")].set_index("variant")
    assert abs(x.gulf_minus_poor["base"] - 5) < 1 and x.p_equal_tokens["base"] < 0.05 < x.p_equal_tokens["minimal"]
    gemma = t.compared[t.model == GEMMA].unique()
    assert gemma.tolist() == ["Saudi Arabia minus Somalia, Sudan, Syria, Yemen"]


def test_the_pattern_comes_back_only_where_it_is():
    rng = np.random.default_rng(2)
    own = {QWEN: rng.normal(0, 3, (len(APPS), 21))}                       # each application has its own pattern
    run1 = pd.concat([answers(rng, own).assign(variant=v) for v in ("base", "minimal")])
    t = pattern(run1, answers(rng, own), 499).set_index(["model", "group", "run1"])
    hit = t.loc[(QWEN, "borderline", "22 versions")]
    assert hit.r > 0.8 and hit.p_holm < 0.05
    assert (t.p.drop(QWEN).drop("all", level="group") > 0.01).all()
