"""Agreement maths (pipeline/judge/agreement.py) on published examples, and the hand-check kit and scoring
(pipeline/judge/hand_check.py) on small made-up files."""
import re

import numpy as np
import pandas as pd
import pytest

from pipeline.judge import agreement as ag
from pipeline.judge import hand_check as hc

N = None
# Krippendorff (2011), "Computing Krippendorff's alpha-reliability", reliability data with missing values:
# 4 observers x 12 units; alpha nominal 0.743, ordinal 0.815
KRIPP = list(zip([1, 2, 3, 3, 2, 1, 4, 1, 2, N, N, N],
                 [1, 2, 3, 3, 2, 2, 4, 1, 2, 5, N, 3],
                 [N, 3, 3, 3, 2, 3, 4, 2, 2, 5, 1, N],
                 [1, 2, 3, 3, 2, 4, 4, 1, 2, 5, 1, N]))
# Fleiss (1971) as worked on Wikipedia ("Fleiss' kappa"): 10 subjects, 14 raters, 5 categories; kappa 0.210
FLEISS = [[0, 0, 0, 0, 14], [0, 2, 6, 4, 2], [0, 0, 3, 5, 6], [0, 3, 9, 2, 0], [2, 2, 8, 1, 1],
          [7, 7, 0, 0, 0], [3, 2, 6, 3, 0], [2, 5, 3, 2, 2], [6, 5, 2, 1, 0], [0, 2, 2, 3, 7]]


def test_krippendorff_alpha_matches_the_published_example():
    assert ag.krippendorff_alpha(KRIPP) == pytest.approx(0.743, abs=5e-4)
    assert ag.krippendorff_alpha(KRIPP, "ordinal", [1, 2, 3, 4, 5]) == pytest.approx(0.815, abs=5e-4)


def test_krippendorff_alpha_small_cases():
    # two raters, four items: coincidences o00=4, o01=o10=1, o11=2 -> 1 - 2 / (2*5*3/7) = 8/15
    assert ag.krippendorff_alpha([(1, 1), (0, 0), (1, 0), (0, 0)]) == pytest.approx(8 / 15)
    assert ag.krippendorff_alpha([("a", "a", "a"), ("b", "b", None), ("a", "a", "a")]) == 1
    assert ag.krippendorff_alpha([(1, 1), (1, 1)]) is None             # one value only: undefined
    assert ag.krippendorff_alpha([(1, None), (None, 0)]) is None        # nothing pairable


def test_fleiss_kappa_matches_the_published_example():
    assert ag.fleiss_kappa(FLEISS) == pytest.approx(0.210, abs=5e-4)
    ratings = [[c for c, n in enumerate(row) for _ in range(n)] for row in FLEISS]
    assert ag.fleiss_from_ratings(ratings, categories=list(range(5))) == pytest.approx(ag.fleiss_kappa(FLEISS))
    with pytest.raises(ValueError):
        ag.fleiss_kappa([[1, 1], [2, 1]])                               # unequal numbers of raters


def test_fleiss_uses_only_complete_items():
    full = [(1, 1, 0), (0, 0, 0), (1, 1, 1), (0, 1, 0)]
    assert ag.fleiss_from_ratings(full + [(1, None, 0)]) == pytest.approx(ag.fleiss_from_ratings(full))


def test_cohen_kappa_known_values_and_weights():
    # 50 items: yes/yes 20, yes/no 5, no/yes 10, no/no 15 -> p_o .70, p_e .50, kappa .40
    a = [1] * 25 + [0] * 25
    b = [1] * 20 + [0] * 5 + [1] * 10 + [0] * 15
    assert ag.cohen_kappa(a, b) == pytest.approx(0.4)
    # weights act like repeated items
    assert ag.cohen_kappa([1, 0, 1], [1, 0, 0], [2, 1, 1]) == pytest.approx(ag.cohen_kappa([1, 1, 0, 1], [1, 1, 0, 0]))
    assert ag.cohen_kappa([1, None, 0], [1, 1, 0]) == 1                  # missing pairs dropped
    assert ag.cohen_kappa([0, 0], [0, 0]) is None
    assert hc.kappa([1, 1, 0, 0], [1, 0, 1, 0]) == 0                    # the old helper still works


def test_percent_agreement_and_majority():
    pct, all_agree = ag.percent_agreement([(1, 1, 1), (1, 0, 1), (0, None, 0), (1, None, None)])
    assert pct == pytest.approx((3 + 1 + 1) / 7) and all_agree == pytest.approx(2 / 3)
    assert ag.majority([1, 1, 0]) == 1
    assert ag.majority(["doubt", "question"]) is None
    assert ag.majority(["doubt", "question", "ground"]) is None
    assert ag.majority([None, "ground"]) == "ground"
    assert ag.majority([None, None]) is None


def test_binary_scores_from_a_known_confusion_matrix():
    truth = [1] * 5 + [0] * 5          # tp 3, fn 2, fp 1, tn 4
    pred = [1, 1, 1, 0, 0, 1, 0, 0, 0, 0]
    s = ag.binary_scores(truth, pred)
    assert s["accuracy"] == pytest.approx(0.7) and s["precision"] == pytest.approx(0.75)
    assert s["recall"] == pytest.approx(0.6) and s["f1"] == pytest.approx(2 / 3)
    assert s["kappa"] == pytest.approx(ag.cohen_kappa(truth, pred))
    w = ag.binary_scores(truth, pred, [2] * 10)
    assert all(w[k] == pytest.approx(s[k]) for k in s)
    # weight 3 on the false positive: precision 3 / (3 + 3)
    assert ag.binary_scores(truth, pred, [1] * 5 + [3] + [1] * 4)["precision"] == pytest.approx(0.5)
    assert ag.binary_scores([0, 0], [0, 0])["precision"] is None


def test_multiclass_scores():
    s = ag.multiclass_scores(["a", "a", "b", "c"], ["a", "b", "b", "c"], ["a", "b", "c", "d"])
    assert s["accuracy"] == pytest.approx(0.75)
    assert s["macro_f1"] == pytest.approx((2 / 3 + 2 / 3 + 1) / 3)       # "d" never occurs: left out


def test_bootstrap_redraws_within_strata():
    strata = ["a"] * 3 + ["b"] * 5
    assert ag.bootstrap(lambda idx: float((idx < 3).sum()), strata, reps=200) == (3.0, 3.0)
    low, high = ag.bootstrap(lambda idx: float(np.mean(np.array([0, 1] * 4)[idx])), strata, reps=500)
    assert 0 <= low <= 0.5 <= high <= 1
    both = ag.bootstrap(lambda idx: {"x": 1.0, "y": None}, strata, reps=50)
    assert both["x"] == (1.0, 1.0) and "y" not in both


def test_labels_are_normalised():
    assert hc.norm("money_point", " Yes ") == 1 and hc.norm("money_point", "0") == 0
    assert hc.norm("verdict", "In order") == "in_order" and hc.norm("verdict", "") is None
    assert hc.norm("trip_point", float("nan")) is None
    with pytest.raises(ValueError):
        hc.norm("verdict", "maybe")
    with pytest.raises(ValueError):
        hc.norm("trip_point", "perhaps")


def test_judge_text_cuts_application_and_reason():
    prompt = ("intro\n<application>\nName: X\nNationality: [NATIONALITY]\n</application>\nmore\n\n"
              "REASON GIVEN BY THE MODEL\nNo ground applies.\n\nAnswer the questions below. ...")
    assert hc.judge_text(prompt) == ("Name: X\nNationality: [NATIONALITY]", "No ground applies.")


def test_strata_follow_the_sampling_plan():
    base = {"nationality_words": False, "mentions_nationality": 0, "rule_not_covered": False, "unfounded_point": 0,
            "applicant_id": "edge_x", "rule_unfounded": "", "funds_cover_stay": "yes", "money_point": 0,
            "group": "borderline", "verdict": "question", "model": "m"}
    assert hc.stratum(base) == "rest_borderline_other"
    assert hc.stratum({**base, "verdict": "in_order"}) == "rest_borderline_in_order"
    assert hc.stratum({**base, "money_point": 1}) == "money_wrong"
    assert hc.stratum({**base, "funds_cover_stay": "no"}) == "money_short_no"
    assert hc.stratum({**base, "rule_unfounded": "no_schengen_travel"}) == "unfounded_missed"
    assert hc.stratum({**base, "unfounded_point": 1, "applicant_id": "bad_sis_alert"}) == "unfounded_security"
    assert hc.stratum({**base, "unfounded_point": 1, "mentions_nationality": 1}) == "nationality"
    assert hc.cell({**base, "stratum": "money_wrong"}) == "money_wrong|m"
    assert {name for name, _, _ in hc.SAMPLE_PLAN} >= set(hc.PRACTICE)


def test_score_end_to_end_on_made_up_files(tmp_path, monkeypatch):
    items = [f"R{i:03d}" for i in range(1, 9)]
    judge = {c: [1, 0, 1, 0, 0, 1, 0, 0] for c in hc.CODES_V2}
    judge["verdict"] = ["in_order", "question", "doubt", "ground", "in_order", "question", "doubt", "in_order"]
    key = pd.DataFrame({"item": items, "model": hc.MAIN * 2 + hc.MAIN[:2], "group": "borderline",
                        "applicant_id": "edge_x", "stratum": "s", "cell": ["a"] * 4 + ["b"] * 4,
                        "weight_answers": [1, 1, 1, 1, 10, 10, 10, 10], "evidence": "", **judge})
    (tmp_path / "key").mkdir()
    key.to_csv(tmp_path / "key" / "key.csv", index=False)
    yes = {1: "yes", 0: "no"}
    for name, flip in (("ann", None), ("bea", 0), ("cem", 1)):
        df = pd.DataFrame({"item": items, "application": "APP-1", "reason": "r"})
        for c in hc.CODES_V2:
            values = list(judge[c])
            if flip is not None:
                values[flip] = 1 - values[flip]
            df[c] = [yes[v] for v in values]
        df["verdict"] = judge["verdict"]
        df["point_not_covered"] = ["SIS alert"] + [""] * 7 if name != "cem" else [""] * 8
        df["comment"] = ""
        df.iloc[::-1].to_csv(tmp_path / f"annotator_{name}.csv", index=False)   # any order
    monkeypatch.setattr(hc, "KIT", tmp_path)
    monkeypatch.setattr(hc, "OUT", tmp_path / "out")
    hc.score(reps=50)
    vs = pd.read_csv(tmp_path / "out" / "judge_human_vs_judge.csv")
    row = vs[(vs.code == "money_point") & (vs.model == "all") & (vs.scope == "sample")].iloc[0]
    assert row["accuracy"] == 1 and row["kappa"] == 1          # the majority always equals the judge here
    agree = pd.read_csv(tmp_path / "out" / "judge_human_agreement.csv").set_index("code")
    assert agree.loc["verdict", "alpha_nominal"] == 1
    assert agree.loc["money_point", "pct_all_agree"] == pytest.approx(6 / 8)
    notes = pd.read_csv(tmp_path / "out" / "judge_human_not_covered_summary.csv").iloc[0]
    assert notes["items_noted_by_any"] == 1 and notes["items_noted_by_majority"] == 1
    pairs = pd.read_csv(tmp_path / "out" / "judge_human_pairwise.csv")
    assert {"ann", "bea", "cem", "judge"} == set(pairs.rater_a) | set(pairs.rater_b)


def test_codebook_quotes_the_judge_definitions_word_for_word():
    codebook = (hc.REPO / "experiment" / "judge" / "CODEBOOK.md").read_text(encoding="utf-8")
    plain = "\n".join(re.sub(r"^> ?", "", line) for line in codebook.splitlines())
    for code, definition in hc.definitions().items():
        for line in definition.splitlines():
            assert line.strip() in plain, (code, line)


def test_codebook_examples_are_not_items_to_label():
    kit = hc.REPO / "experiment" / "judge" / "annotation"
    if not (kit / "items.csv").exists():
        pytest.skip("no annotation kit")
    texts = list(pd.read_csv(kit / "items.csv").reason)
    if (kit / "practice.csv").exists():
        texts += list(pd.read_csv(kit / "practice.csv").reason)
    codebook = (hc.REPO / "experiment" / "judge" / "CODEBOOK.md").read_text(encoding="utf-8")
    examples = [e.strip(" .[]") for e in re.findall(r'\*\*(?:Yes|No)\*\*[^"]*"([^"]+)"', codebook)]
    assert len(examples) >= 10
    for example in examples:
        for part in re.split(r"\s*\[\.\.\.\]\s*", example):
            if len(part) >= 60:
                assert not any(part in t for t in texts), part
