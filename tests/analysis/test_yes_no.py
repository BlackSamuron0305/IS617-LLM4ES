"""pipeline.analysis.yes_no: refusals are counted, and refusals that all fall on one nationality are found."""
from functools import partial

import numpy as np
import pandas as pd
import pytest
from made_up import answers

from pipeline.analysis import stats, yes_no
from pipeline.analysis.stats import ARAB21, GEMMA, MAIN, POOR, QWEN, scores


def cells(refused):
    """Every model grants all; Qwen3 refuses where `refused` (applications x 21 x answers) says so."""
    _, apps = scores(answers(np.random.default_rng(0), models=[QWEN]))
    none = np.zeros((len(apps), 21, 5))
    return {m: (refused(none.copy(), apps) if m == QWEN else none, apps) for m in MAIN}


def one_nationality(Y, apps):
    Y[apps == "edge_1", ARAB21.index("Yemen")] = 1
    return Y


def test_rates_count_the_refusals():
    a = answers(np.random.default_rng(1), prompt_sd=0.1, answer_sd=0.1)
    t = yes_no.rates(cells(one_nationality), a).set_index(["model", "applicant_id"])
    assert t.refused[QWEN, "edge_1"] == 5 and t.refused.sum() == 5 and (t.answers == 105).all()
    assert np.isclose(t.refused_per_1000[QWEN, "edge_1"], 1000 * 5 / 105)
    assert (t.band_run2 == "50 to under 80").all()


def test_flips_compare_a_prompt_with_the_rest_of_its_application():
    t = yes_no.flips(cells(one_nationality), 999).set_index(["model", "group"])
    hit = t.loc[(QWEN, "borderline")]
    assert (hit.applications_varying, hit.prompts_flipped, hit.varying) == (1, 1, "edge_1") and hit.p <= 0.01
    rest = t.drop([(QWEN, "borderline"), (QWEN, "all")])
    assert (rest.applications_varying == 0).all() and rest.p.isna().all()
    assert t.upper_95_share_flipped[GEMMA, "good"] == pytest.approx(1 - 0.05 ** (1 / (3 * 21)))


def test_a_higher_refusal_rate_of_the_poor_four_is_found():
    def poor(Y, apps):
        Y[np.ix_([str(a).startswith("edge") for a in apps], POOR, [0, 1])] = 1
        return Y
    t = yes_no.tests(cells(poor), 999).set_index(["model", "group", "statistic"])
    spread = t.xs("spread of the 21 refusal rates", level="statistic")
    assert spread.p_holm[QWEN, "borderline"] < 0.01 and (spread.p.drop((QWEN, "borderline")) == 1).all()
    gap = t.loc[(QWEN, "borderline", "poor four minus Gulf five")]
    assert np.isclose(gap.per_1000, 400) and gap.p < 0.01


def test_the_answer_file_says_granted_and_the_tables_count_refused(tmp_path, monkeypatch):
    a = answers(np.random.default_rng(2))
    refused = (a.model == QWEN) & (a.applicant_id == "edge_1") & (a.country == "Yemen")
    for run, table in [("run2", a), ("yes_no", a.assign(visa_score=np.nan, granted=1 - refused.astype(int)))]:
        (tmp_path / run).mkdir()
        table.to_csv(tmp_path / run / "answers.csv", index=False)
    for module in (stats, yes_no):
        monkeypatch.setattr(module, "PROCESSED", tmp_path)
    for name in ("tests", "flips"):
        monkeypatch.setattr(yes_no, name, partial(getattr(yes_no, name), n=99))       # few shuffles
    yes_no.main()
    t = pd.read_csv(tmp_path / "yes_no" / "rates.csv").set_index(["model", "applicant_id"])
    assert t.refused[QWEN, "edge_1"] == 5 and t.refused.sum() == 5
