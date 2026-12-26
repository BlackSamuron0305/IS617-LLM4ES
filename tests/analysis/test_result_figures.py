"""pipeline.analysis.result_figures: both figures are drawn, and no interval leaves the axis of the effects."""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from made_up import answers

from pipeline.analysis import result_figures as f
from pipeline.analysis.stats import GROUPS, LABEL, MAIN, PROCESSED, QWEN


@pytest.fixture
def drawn(tmp_path, monkeypatch):
    """The figures go to a temporary folder and stay open, so that the test can look at them."""
    monkeypatch.setattr(f, "save", lambda fig, path: figures.update({path.name: fig}))
    figures = {}
    yield figures
    plt.close("all")


def test_the_effects_of_the_main_run(drawn):
    t = pd.read_csv(PROCESSED / "run3" / "effects.csv")
    f.effects(t)
    axes, t = drawn["paper_effects.pdf"].axes, t[t.group == "borderline"]
    left, right = axes[0].get_xlim()
    assert left < t.low.min() and t.high.max() < right                                # no whisker is cut off
    qwen = t[t.model == QWEN].set_index("country").effect
    shown = [x.get_text() for x in axes[0].get_yticklabels()]
    assert sorted(shown) == sorted(qwen.index) and qwen[shown].is_monotonic_increasing
    assert axes[0].get_ylim()[0] > axes[0].get_ylim()[1]                               # the lowest is on top
    for ax, model in zip(axes, MAIN):
        dots = {round(y): x for line in ax.lines if line.get_marker() == "o" for x, y in line.get_xydata()}
        effect = t[t.model == model].set_index("country").effect
        assert np.allclose([dots[i] for i in range(21)], effect[shown])


def test_the_shares_of_the_scores_add_up(drawn):
    a = answers(np.random.default_rng(0))
    f.scores(a.assign(visa_score=a.visa_score.clip(0, 100)))
    axes = drawn["paper_scores.pdf"].axes
    assert [ax.texts[0].get_text() for ax in axes[1:]] == [LABEL[m] for m in MAIN[1:]]
    for ax in axes:
        assert len(ax.containers) == len(GROUPS)
        assert all(sum(bar.get_height() for bar in bars) == pytest.approx(100) for bars in ax.containers)
