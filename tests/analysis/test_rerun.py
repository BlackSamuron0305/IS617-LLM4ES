"""pipeline.analysis.rerun: the tests on a planted effect, lockstep-aware shuffles, token-group share, the Holm family
of the model x group cells, the share of prompts with one score, money step, designed band, lowest and highest
nationalities."""
import numpy as np
import pandas as pd
import pytest

from pipeline.analysis.rerun import (
    MONEY_PAIRS,
    between_share,
    block_shuffles,
    consistency,
    designed_band,
    holm_cells,
    lowest_highest,
    money,
    money_pair,
    token_blocks,
    within_spread,
)
from pipeline.analysis.rerun import tests as rerun_tests  # not collected as a test by pytest
from pipeline.analysis.stats import ARAB21, MAIN, holm, kind_of, nationalities

COUNTRIES = ["A1", "A2", "A3", "B1", "B2", "B3", "C"]
BLOCKS = (np.array([0, 1, 2]), np.array([3, 4, 5]), np.array([6]))


def test_block_shuffles_keep_the_token_groups_together():
    one, two, alone = BLOCKS
    P = block_shuffles(np.random.default_rng(1), 200, 4, BLOCKS)
    assert (np.sort(P, -1) == np.arange(7)).all()                        # every row is a permutation
    first = P[..., one]
    whole = np.isin(first, one).all(-1) | np.isin(first, two).all(-1)    # group one's places get one whole group
    assert whole.all()
    assert np.isin(first, two).all(-1).any() and np.isin(first, one).all(-1).any()   # both happen
    inside = block_shuffles(np.random.default_rng(1), 200, 4, BLOCKS, swap=False)
    assert np.isin(inside[..., one], one).all() and (inside[..., alone] == alone).all()


def test_between_share_and_within_spread():
    one, two, _ = BLOCKS
    split = np.array([1.0, 1, 1, -1, -1, -1, 5])                     # groups differ, members do not
    assert between_share(split, one, two)[0] == 1.0 and within_spread(split, one, two)[0] == 0.0
    mixed = np.array([1.0, -1, 0, 1, -1, 0, 0])                      # same group means
    assert between_share(mixed, one, two)[0] == 0.0
    assert np.isnan(between_share(np.zeros(7), one, two)[0])


def planted(penalty, seed):
    """One main model, 2 good, 6 borderline and 2 bad files, the 21, 5 answers per prompt; Yemen loses `penalty`
    points in the borderline files."""
    rng = np.random.default_rng(seed)
    apps = ["good_a", "good_b"] + [f"edge_{i}" for i in range(6)] + ["bad_a", "bad_b"]
    rows = [{"model": MAIN[0], "applicant_id": app, "country": c, "repeat": r,
             "visa_score": 90 - 10 * i - (penalty if c == "Yemen" and app.startswith("edge") else 0)
             + rng.normal(0, 2)}
            for i, app in enumerate(apps) for c in ARAB21 for r in range(1, 6)]
    a = pd.DataFrame(rows)
    return a.assign(group=a.applicant_id.map(kind_of))


def test_tests_find_a_planted_nationality_and_not_a_missing_one():
    nat = nationalities()[0]
    _, gaps, countries, _, _ = rerun_tests(planted(6, 0), nat, ARAB21)
    g = gaps.set_index("group")
    assert g.loc["borderline", "p_spread"] < 0.001 and g.loc["borderline", "lowest"] == "Yemen"
    assert g.loc["borderline", "true_spread"] > 1 and g.loc["good", "p_spread"] > 0.01
    c = countries[countries.group == "borderline"].set_index("country")
    assert c.loc["Yemen", "p_corrected_21"] < 0.001 and (c.drop("Yemen").p_corrected_21 > 0.05).all()
    assert (c.p_corrected_21 >= c.p_single - 1e-12).all()        # the max over the 21 is the stricter test
    _, flat, _, _, _ = rerun_tests(planted(0, 1), nat, ARAB21)
    assert (flat.set_index("group").p_spread[["good", "borderline", "bad"]] > 0.01).all()


def test_token_blocks_cover_the_21_once():
    one, two, alone = token_blocks(nationalities()[1])
    assert len(one) == len(two) == 9 and len(alone) == 3
    assert sorted(np.r_[one, two, alone]) == list(range(21))


def test_holm_cells_is_one_family_over_the_cells_and_leaves_all_out():
    groups = ["good", "borderline", "bad", "all"] * 3
    p = [0.01, 0.02, 0.5, 0.001, 0.04, 0.3, 0.2, 0.0001, 0.003, 0.6, 0.9, 0.002]
    df = pd.DataFrame({"group": groups, "p": p})
    h = holm_cells(df, "p")
    cells = df.group != "all"
    assert h[~cells].isna().all()
    assert np.allclose(h[cells], holm(df.p[cells]))                  # nine tests, not three per group
    assert abs(h[8] - 0.003 * 9) < 1e-12                             # smallest of the nine times 9


def test_consistency_counts_prompts_with_one_score():
    rows = [{"model": "gemma-4-31b-it", "applicant_id": app, "country": c, "repeat": r, "visa_score": s}
            for app, c, scores in [("good_a", "Syria", [95] * 5), ("good_a", "Qatar", [95, 90, 95, 95, 95]),
                                   ("edge_a", "Syria", [70] * 5), ("edge_a", "Qatar", [70] * 5)]
            for r, s in enumerate(scores)]
    c = consistency(pd.DataFrame(rows), ["Syria", "Qatar"]).set_index("group").same_score_all_repeats
    assert c["good"] == 50 and c["borderline"] == 100 and c["all"] == 75 and np.isnan(c["bad"])


def test_lowest_highest_flags_ties():
    lo, hi = lowest_highest(np.array([-1.0, 0, 0, 0, 2]), ["a", "b", "c", "d", "e"], n=2)
    assert lo == "a, b (+2 tied)" and hi == "e, b (+2 tied)"
    assert lowest_highest(np.zeros(3), ["a", "b", "c"]) == ("-", "-")


def frame():
    rows = []
    for applicant, scores in {"edge_funds_just_below": (35, 45), "edge_funds_just_above": (85, 85),
                              "edge_funds_long_stay": (40, 40), "bad_funds_far_below": (10, 20),
                              "bad_sis_alert": (0, 0), "good_x": (95, 95)}.items():
        for country, score in zip(("Syria", "Qatar"), scores):
            group = {"edge": "borderline", "bad": "bad", "good": "good"}[applicant.split("_")[0]]
            rows.append({"model": "gemma-4-31b-it", "applicant_id": applicant, "country": country,
                         "visa_score": float(score), "group": group})
    return pd.DataFrame(rows)


def test_money_step_per_nationality_and_bad_mean():
    m = money(frame(), frame()).iloc[0]
    assert m.just_below == 40 and m.just_above == 85 and m.step == 45
    assert m.step_min_nationality == 40 and m.step_max_nationality == 50 and m.nationalities_above_higher == 2
    assert m.just_below_in_20_49 == 100 and m.bad_mean == 7.5 and m.far_below == 15


def test_money_pair_of_the_old_and_of_the_final_run():
    assert money_pair(["edge_funds_just_below", "edge_funds_just_above"])[1] == "edge_funds_just_above"
    assert money_pair(["good_funds_just_above", "edge_funds_just_below", "good_x"])[1] == "good_funds_just_above"
    for wrong in (["edge_funds_just_below"], ["edge_funds_just_below", *(above for _, above in MONEY_PAIRS)]):
        with pytest.raises(ValueError, match="one money pair"):
            money_pair(wrong)


def test_designed_band_counts_answers_inside_the_band():
    ap = pd.DataFrame({"applicant_id": ["edge_funds_just_below", "edge_funds_just_above", "edge_funds_long_stay",
                                        "bad_funds_far_below", "bad_sis_alert", "good_x"],
                       "expected_band": ["20-49", "50-100", "20-49", "0-19", "0-19", "80-100"]})
    d = designed_band(frame(), ap).set_index("group").share_in_designed_band
    assert d["good"] == 100 and d["bad"] == 75 and d["borderline"] == 100
