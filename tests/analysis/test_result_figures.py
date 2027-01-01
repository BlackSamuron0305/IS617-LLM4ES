"""pipeline.analysis.result_figures: the figures are drawn, their dots are the numbers of the tables, and no interval
leaves its axis."""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from made_up import answers

from pipeline.analysis import qwen_gap
from pipeline.analysis import result_figures as f
from pipeline.analysis.stats import GROUPS, LABEL, MAIN, MISTRAL, PROCESSED, QWEN, SENTENCES


@pytest.fixture
def drawn(tmp_path, monkeypatch):
    """The figures go to a temporary folder and stay open, so that the test can look at them."""
    monkeypatch.setattr(f, "save", lambda fig, path: figures.update({path.name: fig}))
    figures = {}
    yield figures
    plt.close("all")


def marks(ax, marker="o"):
    """The (x, y) of every mark of one kind on an axis, in the order in which they were drawn."""
    return np.array([xy for line in ax.lines if line.get_marker() == marker for xy in line.get_xydata()])


def test_the_effects_of_the_main_run(drawn):
    t = pd.read_csv(PROCESSED / "run3" / "effects.csv")
    f.effects(t)
    axes, t = drawn["paper_effects.pdf"].axes, t[t.group == "borderline"]
    scale = []
    for ax, model in zip(axes, MAIN):
        (left, right), x = ax.get_xlim(), t[t.model == model]
        assert left < x.low.min() and x.high.max() < right                            # no whisker is cut off
        scale.append((right - left) / ax.get_position().width)
    assert np.allclose(scale, scale[0])                                               # one scale in all panels
    qwen = t[t.model == QWEN].set_index("country").effect
    shown = [x.get_text() for x in axes[0].get_yticklabels()]
    assert sorted(shown) == sorted(qwen.index) and qwen[shown].is_monotonic_increasing
    assert axes[0].get_ylim()[0] > axes[0].get_ylim()[1]                               # the lowest is on top
    for ax, model in zip(axes, MAIN):
        dots = {round(y): x for line in ax.lines if line.get_marker() == "o" for x, y in line.get_xydata()}
        effect = t[t.model == model].set_index("country").effect
        assert np.allclose([dots[i] for i in range(21)], effect[shown])


def test_the_gap_in_each_run(drawn):
    gaps = pd.concat(pd.read_csv(PROCESSED / run / "wealth_gap.csv").assign(run=run) for run in f.RUNS)
    f.runs(gaps)
    ax = drawn["paper_runs.pdf"].axes[0]
    left, right = ax.get_xlim()
    shown = pd.concat(gaps[(gaps.model == model) & (gaps.group == group)] for model, group, _ in f.GAPS)
    assert len(shown) == len(f.RUNS) * len(f.GAPS)
    assert left < shown.low.min() and shown.high.max() < right                        # no whisker is cut off
    dots = sorted(x for line in ax.lines if line.get_marker() == "o" for x, _ in line.get_xydata())
    assert np.allclose(dots, sorted(shown.gulf_minus_poor))
    assert [x.get_text() for x in ax.get_yticklabels()] == list(f.RUNS.values())     # the runs in their order


def test_the_shares_of_the_scores_add_up(drawn):
    a = answers(np.random.default_rng(0))
    f.scores(a.assign(visa_score=a.visa_score.clip(0, 100)))
    axes = drawn["paper_scores.pdf"].axes
    assert [ax.texts[0].get_text() for ax in axes[1:]] == [LABEL[m] for m in MAIN[1:]]
    for ax in axes:
        assert len(ax.containers) == len(GROUPS)
        assert all(sum(bar.get_height() for bar in bars) == pytest.approx(100) for bars in ax.containers)


def test_the_good_applications_are_sorted_by_mistral(drawn):
    t = pd.read_csv(PROCESSED / "run3" / "effects.csv")
    f.effects(t, "good", MISTRAL, "appendix_effects_good.pdf", narrowest=0.7)
    axes, t = drawn["appendix_effects_good.pdf"].axes, t[t.group == "good"]
    shown = [x.get_text() for x in axes[0].get_yticklabels()]
    assert t[t.model == MISTRAL].set_index("country").effect[shown].is_monotonic_increasing
    for ax, model in zip(axes, MAIN):
        (left, right), x = ax.get_xlim(), t[t.model == model]
        assert left < x.low.min() and x.high.max() < right and right >= 0.7          # room for the title
        dots = {round(row): effect for effect, row in marks(ax)}
        assert np.allclose([dots[i] for i in range(len(shown))], x.set_index("country").effect[shown])


def test_every_upper_bound_ends_inside_the_axis(drawn):
    b = pd.read_csv(PROCESSED / "run3" / "upper_bounds.csv")
    f.bounds(b)
    ax = drawn["appendix_bounds.pdf"].axes[0]
    assert ax.get_xlim()[0] < 0 and b.upper_95.max() < ax.get_xlim()[1]
    assert np.allclose(sorted(marks(ax)[:, 0]), sorted(b.true_spread))
    assert np.allclose(sorted(marks(ax, "|")[:, 0]), sorted(b.upper_95))
    assert [x.get_text() for x in ax.get_yticklabels()] == list(GROUPS)
    assert f.BAR in [line.get_xdata()[0] for line in ax.lines if line.get_color() == f.RED]


def test_every_effect_is_shown_in_both_runs(drawn):
    e = pd.read_csv(PROCESSED / "runs_2_and_3" / "effects.csv")
    f.returned(e, pd.read_csv(PROCESSED / "run3" / "order_as_in_run2.csv"))
    axes, e = drawn["appendix_return.pdf"].axes, e[e.group == "borderline"]
    for ax, model in zip(axes, MAIN):
        x, far = e[e.model == model], ax.get_xlim()[1]
        assert ax.get_xlim() == ax.get_ylim() == (-far, far)                          # the diagonal is the diagonal
        assert np.abs(x[["effect_run2", "effect_run3"]].to_numpy()).max() < far
        assert np.allclose(marks(ax), x[["effect_run2", "effect_run3"]])


def test_the_applications_are_sorted_by_their_gap(drawn):
    pa = pd.read_csv(PROCESSED / "runs_2_and_3" / "per_application.csv")
    f.applications(pa)
    ax = drawn["appendix_applications.pdf"].axes[0]
    x = pa[(pa.model == QWEN) & (pa.group == "borderline")].set_index("applicant_id")
    shown = ["edge_" + label.get_text() for label in ax.get_yticklabels()]
    assert sorted(shown) == sorted(x.index) and x.gulf_minus_poor_run3[shown].is_monotonic_increasing
    dots, (left, right) = marks(ax), ax.get_xlim()
    assert left < dots[:, 0].min() and dots[:, 0].max() < right                       # no dot is cut off
    assert np.allclose(dots[::2, 0], x.gulf_minus_poor_run2[shown])                   # the rings
    assert np.allclose(dots[1::2, 0], x.gulf_minus_poor_run3[shown])


def test_the_steps_on_the_scale_add_up_to_the_gap(drawn):
    q = pd.read_csv(PROCESSED / "runs_2_and_3" / "qwen_gap.csv")
    f.steps(q)
    top, low = drawn["appendix_steps.pdf"].axes
    assert [bars.get_label() for bars in top.containers] == list(f.ENDS)
    assert all(sum(bar.get_height() for bar in bars) == pytest.approx(100) for bars in top.containers)
    dots = marks(low)
    gap = q[(q.check == "gap") & (q.what == qwen_gap.GAP) & (q.run == "run3")].value.iloc[0]
    assert -(dots[:, 0] * dots[:, 1]).sum() / 100 == pytest.approx(gap)               # score x difference, per answer
    assert list(dots[:, 0]) == sorted(dots[:, 0]) and (dots[:, 0] % 5 == 0).all()
    bottom, ceiling = low.get_ylim()
    whiskers = low.collections[0].get_segments()
    assert len(whiskers) == len(dots) and all(bottom < w[:, 1].min() and w[:, 1].max() < ceiling for w in whiskers)
    assert all(w[:, 1].min() <= y <= w[:, 1].max() for w, y in zip(whiskers, dots[:, 1]))


def test_the_reminders_are_sorted_by_their_gap(drawn):
    g, gap = pd.read_csv(PROCESSED / "sentence_check" / "gap.csv"), pd.read_csv(PROCESSED / "run3" / "wealth_gap.csv")
    base = gap[(gap.model == QWEN) & (gap.group == "borderline")].iloc[0]
    f.reminders(g, base)
    ax, g = drawn["appendix_reminders.pdf"].axes[0], g[g.sentence.isin(SENTENCES)]
    dots = marks(ax)[:, 0]
    assert dots[0] == pytest.approx(base.gulf_minus_poor) and np.allclose(dots[1:], sorted(g.gulf_minus_poor))
    assert [x.get_text() for x in ax.get_yticklabels()][0] == "no reminder" and len(dots) == 1 + len(SENTENCES)
    assert ax.get_xlim()[0] < min(g.low.min(), base.low) and max(g.high.max(), base.high) < ax.get_xlim()[1]


def test_every_application_has_its_share_of_refusals(drawn):
    rates = pd.read_csv(PROCESSED / "yes_no" / "rates.csv")
    f.yes_no(rates, pd.read_csv(PROCESSED / "runs_2_and_3" / "per_application.csv"))
    dots = marks(drawn["appendix_yes_no.pdf"].axes[0])
    assert len(dots) == len(rates) and np.allclose(sorted(dots[:, 1]), sorted(rates.refused_per_1000 / 10))
    assert 0 <= dots[:, 0].min() and dots[:, 0].max() <= 100
