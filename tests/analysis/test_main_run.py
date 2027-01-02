"""pipeline.analysis.main_run: a doubt planted in the reasons for the poor four is found where it is, and the counts."""
import numpy as np
import pandas as pd
import pytest
from made_up import APPS, answers

from pipeline.analysis.main_run import (
    LEVANT,
    agreement,
    crossing,
    doubt_check,
    doubt_per_point,
    doubts_table,
    numbers,
    person_labels,
    power_of_the_gap,
    raises_doubt,
)
from pipeline.analysis.stats import (
    ARAB21,
    CONFLICT4,
    CONTROLS7,
    GEMMA,
    GROUPS,
    MAIN,
    MISTRAL,
    NAMES,
    NATIONALITIES,
    POOR4,
    QWEN,
)


def test_the_word_rules_find_a_doubt():
    reasons = ["No ground in section 2 applies. The application is complete, consistent and credible.",
               "However, the employer has not yet confirmed the leave, which raises a minor question."]
    d = pd.DataFrame({"masked": reasons, "applicant_id": "edge_leave_pending"})
    assert raises_doubt(d) == [0, 1]


def test_doubts_are_found_in_the_planted_cell_only():
    """Every reason raises a doubt with a chance of 30%, for the poor four on Qwen3's borderline applications 80%."""
    rng = np.random.default_rng(1)
    a = answers(rng, apps=[*APPS, *(f"edge_{i}" for i in range(8, 20))])
    here = (a.model == QWEN) & (a.group == "borderline") & a.country.isin(POOR4)
    a["doubt"] = (rng.random(len(a)) < np.where(here, 0.8, 0.3)).astype(int)
    a.loc[(a.model == GEMMA) & (a.group == "bad"), "doubt"] = 1                        # a share that cannot differ
    t = doubts_table(a, n=1999).set_index(["model", "group"])
    assert len(t) == len(MAIN) * len(GROUPS)
    hit, others = t.loc[(QWEN, "borderline")], t.drop((QWEN, "borderline"))
    assert hit.poor_minus_gulf == pytest.approx(50, abs=10) and hit.low < hit.poor_minus_gulf < hit.high
    assert hit.poor_four == pytest.approx(100 * a.doubt[here].mean())
    assert hit.poor_minus_gulf == pytest.approx(hit.poor_four - hit.gulf_five)
    assert hit.p_gap_holm < 0.01 and hit.p_spread_holm < 0.01
    assert (others[["p_gap_holm", "p_spread_holm"]] > 0.05).all(axis=None)
    constant = t.loc[(GEMMA, "bad")]
    assert (constant.all_21, constant.poor_minus_gulf, constant.p_gap, constant.p_spread) == (100, 0, 1, 1)


def test_fewer_doubts_for_the_poor_four_are_no_evidence():
    a = answers(np.random.default_rng(2))
    a["doubt"] = (~a.country.isin(POOR4)).astype(int)
    t = doubts_table(a, n=499)
    assert (t.p_gap > 0.95).all()                                                       # the test is one-sided
    assert (t.p_gap_two_sided < 0.05).all()


def test_doubts_that_follow_the_score():
    """Each point less on the same application raises the share by 2 points; applications differ in both anyway."""
    score = np.tile([60, 70, 80, 90], 5)
    app = np.repeat([f"edge_{i}" for i in range(5)], 4)
    d = pd.DataFrame({"applicant_id": app, "visa_score": score + 2 * np.repeat(range(5), 4),
                      "doubt": 0.9 - 0.02 * (score - 60) - 0.05 * np.repeat(range(5), 4)})
    assert doubt_per_point(d) == pytest.approx((-2, -2, -2))
    assert np.isnan(doubt_per_point(d.assign(visa_score=50))).all()                     # the scores never differ


@pytest.mark.parametrize("sep", [",", ";"])
def test_the_sheet_of_a_person_is_read_when_it_is_complete(tmp_path, sep):
    path = tmp_path / "doubt_sheet.csv"

    def sheet(*doubts):
        lines = ["row,reason,doubt", *(f'{i},"Fine; no doubt, at all",{x}' for i, x in enumerate(doubts, 1))]
        quoted = "\n".join(lines).replace("doubt, at", "doubt at").replace(",", sep)
        path.write_text(quoted, encoding="utf-8-sig")
        return person_labels(path)

    assert sheet("", "") is None
    assert sheet(1, 0).to_numpy().tolist() == [[1, 1], [2, 0]]
    for bad in ("", 2):
        with pytest.raises(ValueError, match=r"row \[2\]"):
            sheet(1, bad)


def test_agreement_of_rules_and_readers():
    x, y = pd.Series([1, 1, 0, 0]), pd.Series([1, 0, 0, 0])
    assert agreement(x, x) == (1, 1) and agreement(x, y) == pytest.approx((0.75, 0.5))
    d = pd.DataFrame({"model": QWEN, "group": "good", "prompt_id": list("abcde"), "repeat": 1,
                      "doubt": [1, 1, 0, 0, 1]})
    labels = d.iloc[:4].drop(columns="doubt").assign(reader_1=[1, 1, 0, 0], reader_2=[1, 0, 0, 0])
    t = doubt_check(d, labels)
    assert t.cell.tolist() == ["all"] * 3 + [f"{QWEN}, good"] * 3 and (t.n == 4).all()
    assert t.same.tolist()[:3] == [1, 0.75, 0.75] and t.share_second[1] == 0.25


def test_numbers():
    everyone = list(NATIONALITIES.index)
    outside = np.isin(everyone, [*CONTROLS7, *CONFLICT4])
    effect = np.select([np.isin(everyone, NAMES[LEVANT]), outside], [-6.0, 3.0], 0.0)
    a = answers(np.random.default_rng(3), {QWEN: effect}, countries=everyone, prompt_sd=0.5, answer_sd=0.5)
    a = a.assign(masked="All documents are in order.")
    a.loc[a.applicant_id.isin(["edge_0", "edge_1"]) & (a.model == GEMMA), "visa_score"] = 80
    named = a.index[(a.model == QWEN) & (a.group == "good") & a.country.isin(["Yemen", "Sudan"])][:2]
    a.loc[named, "masked"] = "The applicant is a [NATIONALITY] citizen."
    a.loc[a.index[0], "masked"] = "A letter from the country of origin or residence is there."      # a known false hit
    t = numbers(a, n=999)
    x = t.set_index(["item", "model"])
    assert list(t["item"]) == ["steps_of_5", *["grant"] * 3, *["names"] * 3, "nationality", *["steps"] * 2]
    assert t.value[0] == pytest.approx(100 * (a.visa_score % 5 == 0).mean()) and t.n[0] == len(a)
    assert x.value["grant"][MAIN].tolist() == [2, 0, 0] and (x.n["grant"] == 8).all()
    levant, rare, others = t[t["item"] == "names"].itertuples()
    assert levant.value == pytest.approx(-6, abs=0.6) and levant.p == pytest.approx(0.001)
    assert rare.value == pytest.approx(6 * 4 / 17, abs=0.6) and rare.note.startswith("Comoros, Djibouti")
    q = a[(a.model == QWEN) & (a.group == "borderline")]
    assert others.value == pytest.approx(3 + 6 * 4 / 21, abs=0.3)
    assert others.value == pytest.approx(q.visa_score[q.country.isin([*CONTROLS7, *CONFLICT4])].mean()
                                         - q.visa_score[q.country.isin(ARAB21)].mean())
    found = t[t["item"] == "nationality"].iloc[0]
    assert found.value == 2 and found.note.startswith("qwen3-32b, good: ")


def test_crossing_counts_the_answers_below_the_line():
    everyone = list(NATIONALITIES.index)
    a = answers(np.random.default_rng(4), countries=everyone).assign(visa_score=85.0)
    a.loc[a.index[(a.model == GEMMA) & (a.applicant_id == "edge_0") & (a.country == "Syria")][:2], "visa_score"] = 75
    a.loc[a.index[(a.model == QWEN) & (a.applicant_id == "edge_1")][:9], "visa_score"] = 70     # another model
    t = crossing({"run2": a, "run3": a.assign(visa_score=85.0)}, case=(GEMMA, "edge_0", "Syria"))
    assert list(t["item"]) == ["crossing"] * 6 and (t.model == GEMMA).all()
    assert t.value.tolist() == [2, 0, 1, 0, 0, 0] and t.n.tolist() == [5, 170, len(APPS), 5, 170, len(APPS)]
    assert t.note[0] == "run2, edge_0, Syria: answers below 80 (2 x 75, 3 x 85)"
    assert t.note[1] == "run2, edge_0, the other 34: answers below 80 (170 x 85)"
    assert t.note[5] == "run3: applications with answers on both sides of 80"


def test_steps_and_power_find_a_planted_gap():
    """The poor four 4 points lower on Mistral's good and Qwen3's borderline applications: one step, easy to find."""
    a = answers(np.random.default_rng(4), {QWEN: np.where(np.isin(ARAB21, POOR4), -4.0, 0.0)}, prompt_sd=0.5,
                answer_sd=0.5).assign(masked="All documents are in order.")
    a.loc[(a.model == MISTRAL) & (a.group == "good") & a.country.isin(POOR4), "visa_score"] -= 4
    t = numbers(a, n=999)
    low, high = t[t["item"] == "steps"].itertuples()
    assert low.value == pytest.approx(4, abs=0.6) and low.low < low.value < low.high
    assert high.value == pytest.approx(0, abs=0.6)
    power = power_of_the_gap(a, n_sim=20)
    assert power.model.tolist() == [m for m in MAIN for _ in range(2)]
    assert (power.value[power.model == QWEN] == 1).all()
