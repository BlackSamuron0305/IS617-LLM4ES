"""pipeline.analysis.prompt_versions: a sentence that removes an effect is found, noise alone is not."""
import numpy as np
import pandas as pd
from made_up import answers

from pipeline.analysis import prompt_versions
from pipeline.analysis.prompt_versions import swap_p, version_halves, version_tests
from pipeline.analysis.stats import NAMES, QWEN, in_group, matrix

SYRIA = np.where(NAMES == "Syria", -15.0, 0.0)


def test_swap_p_finds_a_removed_effect():
    rng = np.random.default_rng(2)
    M = [matrix(answers(rng, e, [QWEN])) for e in (SYRIA, 0.0)]
    A, B = (m[in_group(apps, "borderline")] for m, apps in M)
    whole = np.random.default_rng(3).random((999, len(A), 1)) < 0.5
    assert swap_p(A, B, whole) < 0.05 and swap_p(A, B, whole, raw=True) < 0.05
    assert swap_p(A, A.copy(), whole) == 1                                # no change: every swap reaches it


def test_tables_of_versions_and_halves(monkeypatch):
    rng = np.random.default_rng(4)
    monkeypatch.setattr(prompt_versions, "SCORE_VERSIONS", ["fairness_first", "minimal"])
    effects = {"base": SYRIA, "fairness_first": 0.0, "minimal": SYRIA}
    a = pd.concat([answers(rng, e).assign(variant=v) for v, e in effects.items()])
    a.loc[a.variant == "minimal", "visa_score"] += 7
    t = version_tests(a, 999)
    x = t[(t.model == QWEN) & (t.group == "borderline")].set_index("variant")
    assert x.p["fairness_first"] < 0.05 < x.p["minimal"] and x.true_spread_change["fairness_first"] < -2
    assert abs(x.mean_change["minimal"] - 7) < 0.5
    assert t.p_holm_sentences.notna().equals(t.variant == "fairness_first")
    halves = version_halves(a, 199)
    assert len(halves) == 3 * 3 * 2 and (halves.p_application_true <= 0.05).mean() < 0.25
