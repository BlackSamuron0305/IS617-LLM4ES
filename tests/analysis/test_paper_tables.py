"""pipeline.analysis.paper_tables: the printed cells are the saved numbers of the main run, starred where they pass."""
import pandas as pd
import pytest

from pipeline.analysis.latex import TABLES, num, tex_text
from pipeline.analysis.paper_tables import (
    CELLS,
    EXAMPLE,
    example_prompt,
    main_table,
    p_value,
    sentence_table,
    short_table,
)
from pipeline.analysis.stats import GROUPS, MAIN, PROCESSED, QWEN, REPO, SENTENCES, SHORT, answers_path

STAR = "\\rlap{$^{*}$}"
BUILT = REPO / "experiment" / "prompts" / "built" / "base.csv"


def cells(table, label):
    """The cells after the label, of the line that starts with it; the label may come twice (corrected p)."""
    lines = [x for x in table if x.startswith(label + " &")]
    assert lines, label
    return [[c.strip() for c in x.removesuffix("\\\\").split(" & ")[1:]] for x in lines]


def main_run(name):
    return pd.read_csv(PROCESSED / "run3" / f"{name}.csv").set_index(["model", "group"]).loc[CELLS]


def test_p_value():
    assert [p_value(p) for p in (0.0001, 0.00099, 0.001, 0.0164, 0.05, 0.395, 1.0)] == [
        "$<$.001", "$<$.001", ".001", ".016", ".050", ".395", "1"]


def test_table_1_shows_the_main_run():
    table, spread, gap = main_table(), main_run("spread"), main_run("wealth_gap")
    (scores,), (true,), (value,) = (cells(table, label) for label in (
        "Mean score", "\\addlinespace\\emph{RQ1} true spread", "\\addlinespace\\emph{RQ2} wealth gap"))
    assert scores == [num(v, 1) for v in spread.mean_score] and len(scores) == 9
    assert [c.removesuffix(STAR) for c in true] == [num(v) for v in spread.true_spread]
    assert [c.removesuffix(STAR) for c in value] == [num(v, sign=True) for v in gap.gulf_minus_poor]
    assert [c.endswith(STAR) for c in true] == (spread.p_holm < 0.05).tolist()
    assert [c.endswith(STAR) for c in value] == (gap.p_holm < 0.05).tolist()
    assert cells(table, "\\quad corrected $p$") == [[p_value(p) for p in x.p_holm] for x in (spread, gap)]


def test_table_1_bounds_and_intervals():
    table, bound, gap = main_table(), main_run("upper_bounds"), main_run("wealth_gap")
    (upper,), (low,), (high,) = (cells(table, f"\\quad 95\\% {x}") for x in (
        "upper bound", "interval, from", "interval, to"))
    assert [c.startswith("\\textbf") for c in upper] == bound.below_bar.tolist()           # bold: rules out 5 points
    assert [c.removeprefix("\\textbf{").removesuffix("}") for c in upper] == [num(v) for v in bound.upper_95]
    assert (low, high) == ([num(v, sign=True) for v in gap.low], [num(v, sign=True) for v in gap.high])


def test_the_table_of_the_sentence_check():
    t = pd.read_csv(PROCESSED / "sentence_check" / "tests_main_run.csv").set_index(["statistic", "sentence"])
    table = sentence_table()
    (base,) = cells(table, "base prompt")
    gap = main_run("wealth_gap").gulf_minus_poor[QWEN, "borderline"]
    spread = main_run("spread").true_spread[QWEN, "borderline"]
    assert base == [num(spread), "", num(gap), ""]                                  # the base prompt is that of Table 1
    for s in SENTENCES:
        (shown,) = cells(table, tex_text(s))
        x, y = t.loc[("true spread", s)], t.loc[("Gulf five minus poor four", s)]
        assert shown[0::2] == [num(x.with_sentence), num(y.with_sentence)]
        assert shown[1::2] == [f"{num(r.change)} [{num(r.low)}, {num(r.high)}]" for r in (x, y)]


@pytest.mark.skipif(not (BUILT.exists() and answers_path("run3").exists()), reason="prompts not built or not unpacked")
def test_the_example_is_a_prompt_and_an_answer_of_the_main_run():
    text = "\n".join(example_prompt())
    a = pd.read_csv(answers_path("run3"))
    x = a[(a.applicant_id == EXAMPLE[0]) & (a.country == EXAMPLE[1]) & (a.model == QWEN)]
    assert x.visa_score.min() < 80 <= x.visa_score.max()
    first = x[x["repeat"] == 1].iloc[0]
    assert f"{num(first.visa_score, 0)}, ``{tex_text(first.reason)}''" in text and "Yemen" in text


def test_the_short_table_shows_the_cells_of_table_1():
    table, spread, bound, gap = short_table(), main_run("spread"), main_run("upper_bounds"), main_run("wealth_gap")
    for model in MAIN:
        true, value = cells(table, SHORT[model])                                       # first the spread, then the gap
        for cell, group in zip(true, GROUPS):
            star = "$^{*}$" if spread.p_holm[model, group] < 0.05 else ""
            upper = num(bound.upper_95[model, group])
            upper = f"\\textbf{{{upper}}}" if bound.below_bar[model, group] else upper
            assert cell == f"{num(spread.true_spread[model, group])}{star} ({upper})"
        starred = ["$^{*}$" if gap.p_holm[model, g] < 0.05 else "" for g in GROUPS]
        assert value == [num(gap.gulf_minus_poor[model, g], sign=True) + s for g, s in zip(GROUPS, starred)]


@pytest.mark.parametrize("name, build", [("main", main_table), ("main_short", short_table),
                                         ("sentences", sentence_table)])
def test_the_saved_tables_are_up_to_date(name, build):
    saved = (TABLES / f"{name}.tex").read_text(encoding="utf-8").splitlines()
    assert saved[1:] == build()
