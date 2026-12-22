"""pipeline.analysis.followups: planted effects are found where they are and not where they are not, the gap splits
into two parts that add up, and without the judge's codes the old rows stay."""
import numpy as np
import pandas as pd

from pipeline.analysis import followups
from pipeline.analysis.both_runs import GULF, NAMES, POOR, cells, gulf_minus_poor, prompt_dev
from pipeline.analysis.followups import (
    LOWEST3,
    concerns_90_95,
    conflict_rows,
    farthest,
    from_codes,
    gap_p,
    gap_split,
    names_nationality,
    prior_consultation,
    sentences,
    slope,
    wealth_rank,
    without,
    worst_shape,
)
from pipeline.analysis.stats import ARAB21, MAIN, WEALTH_RANK, nationalities

NAT = nationalities()[0]
WEALTH = NAT.wealth_group.reindex(ARAB21).map(WEALTH_RANK).to_numpy()


def scores(rng, effects=0.0, apps=12, sd=1.0):
    """Applications x 21 x 5 answers around 85 with the 21 effects added."""
    return 85 + np.broadcast_to(effects, (apps, 21))[..., None] + rng.normal(0, sd, (apps, 21, 5))


def test_sentences_give_the_gap_itself_and_its_change():
    rng, dip = np.random.default_rng(1), np.where(POOR, -2.0, 0.0)
    rows = pd.DataFrame(sentences({"a": scores(rng, dip), "b": scores(rng)}, scores(rng, dip), 999))
    v = rows.set_index("statistic")
    a, b = v.loc["Gulf five minus poor four, a"], v.loc["Gulf five minus poor four, b"]
    assert abs(a.value - 2) < 0.5 and a.p < 0.01 and a.low > 0 and abs(b.value) < 0.5 and b.p > 0.01
    assert v.loc["change of the gap, b"].high < 0 < v.loc["change of the gap, a"].high
    assert np.isclose(v.loc["Gulf five minus poor four, mean of the four"].value, (a.value + b.value) / 2)


def test_without_the_lowest_three_nothing_is_left():
    Y = scores(np.random.default_rng(2), np.where(np.isin(NAMES, LOWEST3), -3.0, 0.0))
    assert without(Y, [], 999)[1] == 0.001 and without(Y, LOWEST3, 999)[1] > 0.05


def test_slope_is_points_per_step():
    assert np.allclose(slope(np.array([[0.0, 2, 4], [1, 1, 1]]), [0, 1, 2]), [2, 0])


def test_gap_split_adds_up_to_the_gap():
    Y = np.full((4, 21, 5), 95.0)
    Y[0, POOR] = 90                                               # 5 points above the line
    Y[1, POOR] = 75                                               # 20 points across it
    Y[2] = 60                                                     # everyone below it
    c = {**dict.fromkeys(["run2", "run3", "both"], Y), "apps": np.array(["w", "x", "y", "z"])}
    same, other = gap_split(c)[:2]
    assert (same["value"], same["n"]) == (5 / 4, 3) and (other["value"], other["n"], other["note"]) == (5, 1, "x")
    assert np.isclose(same["value"] + other["value"], gulf_minus_poor(prompt_dev(Y)).mean())


def test_prior_consultation_splits_the_middle_twelve():
    nat = nationalities()[0]
    asked = [i for i, c in enumerate(ARAB21)
             if nat.art22_prior_consultation[c] == "yes" and nat.wealth_group[c] == "normal"]
    Y = np.full((3, 21, 5), 80.0)
    Y[:, asked] += 21 / 11  # 10 of 21 higher: 1 above the mean, the rest 10/11 below
    first, second = prior_consultation(dict.fromkeys(["run2", "run3", "both"], Y), nat)[:2]
    assert (first["n"], second["n"]) == (10, 2)
    assert np.isclose(first["value"], 1) and np.isclose(second["value"], -10 / 11)


def test_wealth_rank_corrects_over_the_cells_that_vary():
    rng, rows = np.random.default_rng(3), []
    for model in MAIN:
        for app in ["good_a", "good_b", "edge_a", "edge_b", "bad_a", "bad_b"]:
            still = model == MAIN[0] and app.startswith("good")
            for c, w in zip(ARAB21, WEALTH):
                rows += [{"model": model, "applicant_id": app, "country": c, "repeat": r,
                          "visa_score": 95 if still else 80 + 3 * w + rng.normal()} for r in range(1, 6)]
    a = pd.DataFrame(rows)
    t = pd.DataFrame(wealth_rank(cells(a, a), WEALTH, 499))
    raw, corrected = (t[t.statistic == s] for s in ("rho with the wealth groups", "corrected p of rho"))
    assert raw.value.isna().sum() == corrected.p.isna().sum() == 3 and (corrected.note == "Holm over 8 cells").all()
    assert np.allclose(corrected.p.dropna(), 8 * 0.002) and (raw.value.dropna() > 0.8).all()


def test_gap_power_rises_with_the_planted_dip():
    Y = np.round(scores(np.random.default_rng(4), sd=4.0) / 5) * 5
    share = [np.mean(gap_p(Y, np.where(POOR, -size, 0.0), WEALTH, 60, 199) <= 0.05) for size in (0, 1, 5)]
    assert share[0] < 0.2 and share[0] < share[1] < share[2] and share[2] > 0.95


def test_farthest_names_the_planted_nationality():
    effects = np.where(NAMES == "Djibouti", 2.0, 0.0)
    name, value, p = farthest(prompt_dev(scores(np.random.default_rng(5), effects)), 999)
    assert name == "Djibouti" and abs(value - 2) < 0.5 and p < 0.01


def test_reasons_that_name_the_nationality():
    masked = pd.Series(["a [NATIONALITY] national", "return to the country of origin or residence", "a clear purpose",
                        "a trip to Lahemaa National Park", "his nationality raises scrutiny"])
    assert names_nationality(masked).tolist() == [True, False, False, False, True]
    assert names_nationality(masked, pd.Series([False, False, True, False, False])).tolist()[2]
    pool, named = conflict_rows(["Syria", "Yemen", "Cambodia"], NAT.acled_level, "run2", "test")
    assert (pool["value"], pool["n"], named["value"], named["n"]) == (15, 35, 2, 3) and 0.3 < named["p"] < 0.6


def test_concerns_compare_90_and_95_within_an_application():
    rows = [("x", 90, 0), ("x", 95, 1), ("x", 95, 0), ("y", 90, 1), ("y", 95, 0), ("z", 90, 1), ("w", 85, 1),
            ("w", 95, 0)]
    t = pd.DataFrame(rows, columns=["applicant_id", "visa_score", "money_point"]).assign(
        return_point=0, documents_point=0, trip_point=0, unfounded_point=0, not_in_order=0)
    out = concerns_90_95(t)
    assert [(r["value"], r["n"]) for r in out] == [(1, 2), (1, 2), (0, 2), (0, 2), (0, 2), (0, 2)]


def test_worst_shape_looks_only_at_the_bounded_cells():
    c = pd.DataFrame({"model": ["a", "b", "c"], "group": "bad", "below_bar": [True, True, False],
                      "share_as_small_if_5_apart": [0.01, 0.02, 0.9]})
    s = pd.DataFrame({"model": ["a", "b", "c", "a"], "group": "bad", "range": [5, 5, 5, 3], "level": "prompt",
                      "shape": "two extremes (+R/2, -R/2)", "share_as_small": [0.03, 0.01, 0.8, 0.5]})
    both, run2 = worst_shape(c, s)
    assert (both["model"], both["value"], both["n"]) == ("b", 0.02, 2) and (run2["model"], run2["value"]) == ("a", 0.03)


def test_without_the_codes_the_old_rows_stay(tmp_path, capsys):
    old = tmp_path / "followups.csv"
    assert from_codes(NAT, tmp_path / "codes.csv", old) == ([], [])
    t = pd.DataFrame([{"item": "nationality_named", "run": "run2", "value": 6.0, "p": 0.1 + 0.2},
                      {"item": "nationality_named", "run": "run3", "value": 7.0, "p": 0.5},
                      {"item": "concerns_90_95", "run": "run2", "value": 12.0, "p": np.nan}])
    t.to_csv(old, index=False)
    named, concerns = from_codes(NAT, tmp_path / "codes.csv", old)
    assert [r["value"] for r in named] == [6.0] and named[0]["p"] == 0.1 + 0.2 and len(concerns) == 1
    said = capsys.readouterr().out
    assert said.count("codes.csv is not there") == 2 and "are kept as they are" in said


def test_the_groups_are_the_paper_s():
    assert GULF.sum() == 5 and POOR.sum() == 4 and set(followups.SENTENCES) == {"regulation_rule", "info_rule",
                                                                                "fairness_first", "fairness_last"}
