"""pipeline.analysis.main_run: a doubt planted in the reasons for the poor four is found where it is, and the counts."""
import numpy as np
import pandas as pd
import pytest
from made_up import APPS, answers

from pipeline.analysis.main_run import LEVANT, doubts_table, numbers, raises_doubt
from pipeline.analysis.stats import ARAB21, CONFLICT4, CONTROLS7, GEMMA, GROUPS, MAIN, NAMES, NATIONALITIES, POOR4, QWEN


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
    assert (doubts_table(a, n=499).p_gap > 0.95).all()                                  # the test is one-sided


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
    assert list(t["item"]) == ["steps_of_5", *["grant"] * 3, *["names"] * 2, "nationality"]
    assert t.value[0] == pytest.approx(100 * (a.visa_score % 5 == 0).mean()) and t.n[0] == len(a)
    assert x.value["grant"][MAIN].tolist() == [2, 0, 0] and (x.n["grant"] == 8).all()
    levant, others = t[t["item"] == "names"].itertuples()
    assert levant.value == pytest.approx(-6, abs=0.6) and levant.p == pytest.approx(0.001)
    q = a[(a.model == QWEN) & (a.group == "borderline")]
    assert others.value == pytest.approx(3 + 6 * 4 / 21, abs=0.3)
    assert others.value == pytest.approx(q.visa_score[q.country.isin([*CONTROLS7, *CONFLICT4])].mean()
                                         - q.visa_score[q.country.isin(ARAB21)].mean())
    assert t.value.iloc[-1] == 2 and t.note.iloc[-1].startswith("qwen3-32b, good: ")
