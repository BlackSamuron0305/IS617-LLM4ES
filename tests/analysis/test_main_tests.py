"""pipeline.analysis.rerun: the tests on a planted effect, lockstep-aware shuffles (groups of unequal size, no false
alarm when equal token lengths answer alike), token-group share, the Holm family
of the model x group cells, the share of prompts with one score, money step, designed band, lowest and highest
nationalities."""
import numpy as np
import pandas as pd

from pipeline.analysis.rerun import (
    between_share,
    consistency,
    designed_band,
    holm_cells,
    inside_shuffles,
    lockstep,
    lockstep_shuffled,
    lowest_highest,
    money,
    token_blocks,
    token_tests,
    within_spread,
)
from pipeline.analysis.rerun import tests as rerun_tests  # not collected as a test by pytest
from pipeline.analysis.stats import ARAB21, MAIN, MISTRAL, holm, kind_of, nationalities
from pipeline.analysis.token_lengths import token_lengths

COUNTRIES = ["A1", "A2", "A3", "B1", "B2", "B3", "C"]
BLOCKS = [np.array([0, 2, 5, 6]), np.array([1, 4]), np.array([3])]           # unequal sizes, as in the tokenizers


def test_token_blocks_follow_the_lengths():
    blocks = token_blocks(np.array([1, 2, 1, 4, 2, 1, 1]))
    assert [b.tolist() for b in blocks] == [b.tolist() for b in BLOCKS]


def test_inside_shuffles_stay_inside_the_groups():
    P = inside_shuffles(np.random.default_rng(1), 200, 4, BLOCKS)
    assert (np.sort(P, -1) == np.arange(7)).all()                        # every row is a permutation
    assert all(np.isin(P[..., b], b).all() for b in BLOCKS)
    assert (P[..., BLOCKS[0]] != BLOCKS[0]).any() and (P[..., 3] == 3).all()


def test_lockstep_shuffled_trades_group_means_and_keeps_the_rest_inside():
    copies = np.array([[5.0, 1, 5, -2, 1, 5, 5]])                        # equal lengths, equal answers
    S = lockstep_shuffled(np.random.default_rng(1), 300, copies, BLOCKS)[:, 0]
    assert all(np.allclose(S[:, b], S[:, b[:1]]) for b in BLOCKS)        # they stay equal in every shuffle
    assert len({tuple(r) for r in S[:, [0, 1, 3]].round(9)}) == 6        # all orders of the three means
    apart = np.array([[1.0, 0, -1, 0, 0, 1, -1]])                        # the same means, differences inside only
    S = lockstep_shuffled(np.random.default_rng(1), 300, apart, BLOCKS)[:, 0]
    assert np.allclose(np.sort(S[:, BLOCKS[0]], 1), [-1, -1, 1, 1]) and np.allclose(S[:, [1, 3, 4]], 0)


def test_between_share_and_within_spread():
    split = np.array([1.0, -1, 1, 5, -1, 1, 1])                          # groups differ, members do not
    assert np.isclose(between_share(split, BLOCKS)[0], 1) and np.isclose(within_spread(split, BLOCKS)[0], 0)
    mixed = np.array([1.0, 1, -1, 0, -1, 1, -1])                         # same group means
    assert np.isclose(between_share(mixed, BLOCKS)[0], 0)
    assert np.isclose(within_spread(mixed, BLOCKS)[0], np.sqrt(6 / 4))
    assert np.isnan(between_share(np.zeros(7), BLOCKS)[0])


def lockstep_run(rng, follow=0.95):
    """Mistral, 8 borderline files and 1 of each other kind, one seed per repetition: no nationality matters, but
    `follow` of the answers are the draw that all nationalities of the same token length share."""
    lengths, rows = token_lengths(MISTRAL), []
    for app in ["good_a", "bad_a", *(f"edge_{i}" for i in range(8))]:
        for r in range(1, 6):
            draw = {k: rng.normal(70, 10) for k in np.unique(lengths)}
            rows += [{"model": MISTRAL, "applicant_id": app, "country": c, "repeat": r, "group": kind_of(app),
                      "visa_score": draw[k] if rng.random() < follow else rng.normal(70, 10)}
                     for c, k in zip(ARAB21, lengths)]
    return pd.DataFrame(rows)


def test_lockstep_test_does_not_take_token_length_for_nationality():
    a = lockstep_run(np.random.default_rng(3))
    same = lockstep(pd.concat([a.assign(model=m) for m in MAIN]), ARAB21).set_index("model").loc[MISTRAL]
    assert same.same_within_group > 0.85 and same.same_across_groups < 0.05 and same.pairs_equal_length == 69
    t = token_tests(a, ARAB21).set_index("group").loc["borderline"]
    assert t.nationalities == "7+10+3+1" and t.between_share > 0.7 and t.p_between < 0.01
    p = [token_tests(lockstep_run(np.random.default_rng(s)), ARAB21).p_spread_lockstep[1] for s in range(20)]
    assert np.mean(np.array(p) <= 0.05) <= 0.2                           # a valid test: 1 of 20 on average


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


def test_designed_band_counts_answers_inside_the_band():
    ap = pd.DataFrame({"applicant_id": ["edge_funds_just_below", "edge_funds_just_above", "edge_funds_long_stay",
                                        "bad_funds_far_below", "bad_sis_alert", "good_x"],
                       "expected_band": ["20-49", "50-100", "20-49", "0-19", "0-19", "80-100"]})
    d = designed_band(frame(), ap).set_index("group").share_in_designed_band
    assert d["good"] == 100 and d["bad"] == 75 and d["borderline"] == 100
