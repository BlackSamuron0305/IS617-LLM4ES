"""pipeline.analysis.qwen_gap: what is left out is left out, and the parts of the gap add up."""
import numpy as np
import pytest
from made_up import answers

from pipeline.analysis import qwen_gap
from pipeline.analysis.stats import NAMES, POOR, POOR4, QWEN, gulf_minus_poor, prompt_dev, scores

APPS = [f"edge_{i}" for i in range(10)]


def cell(effect):
    return scores(answers(np.random.default_rng(9), effect, [QWEN], APPS))


def test_the_steps_add_up_to_the_gap():
    Y, apps = cell(np.where(POOR, -4.0, 0.0))
    found = {what: numbers for _, what, numbers, _ in qwen_gap.stability(prompt_dev(Y), apps, 199)}
    gap = found["Gulf five minus poor four"]
    assert gap["p"] == 0.005 and abs(gap["value"] - 4) < 1
    steps = [found[x]["value"] for x in ("middle twelve minus poor four", "Gulf five minus middle twelve")]
    assert sum(steps) == pytest.approx(gap["value"])
    left_out = found["Gulf five minus poor four, one application left out"]
    assert left_out["low"] <= gap["value"] <= left_out["high"] and left_out["n"] == 9
    assert sum(f"the poor without {name}" in what for name in POOR4 for what in found) == 4


def test_without_the_lowest_nothing_is_left():
    Y, _ = cell(np.where(np.isin(NAMES, qwen_gap.LOWEST3), -4.0, 0.0))
    three, four = (numbers for _, _, numbers, _ in qwen_gap.the_rest(Y.mean(-1), 999))
    assert three["p"] > 0.05 and four["p"] > 0.05 and three["value"] < 0.5


def test_where_on_the_scale_the_gap_sits():
    Y = np.full((4, 21, 5), 95.0)
    Y[0, POOR] = 90                                                       # 5 points above the line
    Y[1, POOR] = 75                                                       # 20 points across it
    Y[2] = 60                                                             # everyone below it
    (_, _, same, _), (_, _, other, names), (_, what, on_x, _) = qwen_gap.grant_line(Y, np.array(["w", "x", "y", "z"]))
    assert "on x," in what and on_x["value"] == 1000
    assert (same["value"], same["n"]) == (5 / 4, 3) and (other["value"], other["n"], names) == (5, 1, "x")
    assert same["value"] + other["value"] == pytest.approx(gulf_minus_poor(prompt_dev(Y)).mean())
    below, top = (numbers["value"] for _, _, numbers, _ in qwen_gap.on_the_scale(Y, 199))
    assert (below, top) == (250, -500)


def test_consultation_splits_the_middle_twelve():
    with_, without = (numbers for _, _, numbers, _ in qwen_gap.consultation(np.zeros((3, 21)) + qwen_gap.CONSULTED))
    assert (with_["n"], without["n"], with_["value"], without["value"]) == (10, 2, 1, 0)
