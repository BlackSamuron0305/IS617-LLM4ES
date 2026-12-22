"""pipeline.analysis.both_runs: a planted effect is found and no effect is not, the prompt with its ten answers is the
unit of the shuffles, the swaps of the H3 power simulation equal run3's, seeds are fixed."""
import numpy as np
import pandas as pd
import pytest

from pipeline.analysis.both_runs import (
    GULF,
    MIDDLE,
    NAMES,
    POOR,
    VISA_FREE_WORDS,
    against_the_21,
    cell_table,
    cells,
    chance_passes,
    effect_table,
    gap_location,
    h3_power,
    null_effects,
    per_application,
    prompt_dev,
    robust,
    swapped_change,
    upper_bound,
    yn_flips,
)
from pipeline.analysis.rq3_groups import spread_change
from pipeline.analysis.run3 import POOR4, swapped
from pipeline.analysis.stats import ARAB21, MAIN

QWEN = "qwen3-32b"
APPS = ([f"good_{i}" for i in range(3)] + ["edge_contract_ends", "edge_weak_ties_composite", "edge_funds_just_below",
                                          "edge_funds_just_above"] + [f"edge_{i}" for i in range(6)]
        + [f"bad_{i}" for i in range(3)])


def run(rng, poor=0.0, prompt_sd=1.0, answer_sd=1.0, prompt_noise=None):
    """One run's answers of the three models: the poor four `poor` points higher or lower on every application."""
    out = []
    for m, model in enumerate(MAIN):
        noise = rng.normal(0, prompt_sd, (len(APPS), 21)) if prompt_noise is None else prompt_noise[m]
        y = (60 + np.where(np.isin(ARAB21, POOR4), poor, 0.0) + noise)[..., None] + rng.normal(
            0, answer_sd, (len(APPS), 21, 5))
        A, C, R = np.meshgrid(np.arange(len(APPS)), np.arange(21), np.arange(5), indexing="ij")
        out.append(pd.DataFrame({"model": model, "applicant_id": np.asarray(APPS)[A.ravel()],
                                 "country": NAMES[C.ravel()], "repeat": R.ravel() + 1, "visa_score": y.ravel()}))
    return pd.concat(out, ignore_index=True)


def small_table(C):
    return cell_table(C, n_test=999, n_coarse=30, n_fine=60, n_shape=50).set_index(["model", "group"])


def test_planted_effect_is_found_and_no_effect_is_not():
    rng = np.random.default_rng(1)
    with_effect = small_table(cells(run(rng, -5), run(rng, -5)))
    without = small_table(cells(run(rng), run(rng)))
    row = with_effect.loc[(QWEN, "borderline")]
    assert row.p_spread_holm < 0.05 and row.p_gulf_holm < 0.05
    assert row.low < 5 < row.high and abs(row.gulf_minus_poor - 5) < 1
    assert row.true_spread < row.true_upper_95
    assert (without.p_spread_holm > 0.05).all() and (without.p_gulf_holm > 0.05).all()


def test_both_runs_keep_the_prompt_as_the_unit():
    """Noise that belongs to the prompt and comes back in both runs must not shrink with the ten answers: the chance
    spread of both runs stays at that of one run, where ten independent answers would push it down."""
    rng = np.random.default_rng(2)
    shared = rng.normal(0, 3, (3, len(APPS), 21))
    C = cells(*(run(rng, answer_sd=0.01, prompt_noise=shared) for _ in range(2)))
    c = C[QWEN, "borderline"]
    assert c["both"].shape == (10, 21, 10) and c["run2"].shape == (10, 21, 5)
    D2, D = prompt_dev(c["run2"]), prompt_dev(c["both"])
    assert D.shape == (10, 21)
    sd2, sd = (null_effects(d, 400, np.random.default_rng(0)).std() for d in (D2, D))
    assert sd == pytest.approx(sd2, rel=0.02)


def test_false_alarms_stay_near_five_percent():
    rng = np.random.default_rng(3)
    p = []
    for _ in range(25):
        C = cells(run(rng), run(rng))
        for c in C.values():
            D = prompt_dev(c["both"])
            en = null_effects(D, 199, rng).std(1, ddof=1)
            p.append((np.sum(en >= D.mean(0).std(ddof=1)) + 1) / 200)
    assert 0.01 <= np.mean(np.array(p) <= 0.05) <= 0.10                      # 225 cells, expected 11


def test_other_applications_in_the_second_run_stop_the_analysis():
    rng = np.random.default_rng(4)
    a, b = run(rng), run(rng)
    with pytest.raises(ValueError, match="different applications"):
        cells(a, b.replace({"applicant_id": {"edge_0": "edge_new"}}))


def test_bound_and_seeds_are_fixed():
    rng = np.random.default_rng(5)
    Y = cells(run(rng), run(rng))[QWEN, "borderline"]["both"]
    first = upper_bound(Y, 60, 200)
    assert first == upper_bound(Y, 60, 200)
    assert 0 < first[0] < 5 and first[1] > 0


def test_effects_and_chance_band():
    rng = np.random.default_rng(6)
    t = effect_table(cells(run(rng, -5), run(rng, -5)), 300)
    x = t[(t.model == QWEN) & (t.group == "borderline")].set_index("country")
    assert np.allclose(x[["effect_run2", "effect_run3"]].mean(axis=1), x.effect_both)
    assert x.effect_both.sum() == pytest.approx(0, abs=1e-9)
    assert (x.loc[POOR4, "effect_both"] < -x.loc[POOR4, "chance_95_both"]).all()
    assert (x.low_both <= x.effect_both).all() and (x.effect_both <= x.high_both).all()
    assert set(x.nsmallest(4, "effect_both").index) == set(POOR4)


def test_swapped_change_equals_run3s_swaps():
    rng = np.random.default_rng(7)
    A, B, swap = rng.normal(80, 4, (2, 8, 21)), rng.normal(80, 4, (2, 8, 21)), rng.random((40, 8)) < 0.5
    slow = np.stack([swapped(A[i], B[i], swap[:, :, None], lambda x, y: spread_change(x, y)[0]) for i in range(2)])
    assert np.allclose(swapped_change(A, B, swap), slow)


def test_h3_power_rises_with_the_reduction():
    rng = np.random.default_rng(8)
    A, B = (np.clip(np.round(80 + rng.normal(0, 1, (12, 21, 5))), 0, 100) for _ in range(2))
    t = h3_power(A, B, {"x": 2.0}, ratios=(1.0, 0.0), n_sim=100, n_swap=99).set_index("ratio")
    assert t.found_a05[1.0] <= 0.15 and t.found_a05[0.0] >= 0.9
    assert (t.found_holm_first_step <= t.found_a05).all()


def test_yes_no_flips():
    rows = [{"model": m, "run": "main", "variant": "binary_recommendation", "output": "binary", "status": "ok",
             "applicant_id": a, "country": c, "repeat": r, "granted": 1.0}
            for m in MAIN for a in ["good_1", "edge_1", "bad_1"] for c in ARAB21 for r in range(1, 6)]
    raw = pd.DataFrame(rows)
    raw.loc[(raw.model == QWEN) & (raw.applicant_id == "edge_1") & (raw.country == "Yemen"), "granted"] = 0.0
    t = yn_flips(raw, 999).set_index(["model", "group"])
    hit = t.loc[(QWEN, "borderline")]
    assert (hit.applications_varying, hit.prompts_flipped, hit.varying) == (1, 1, "edge_1")
    assert hit.p_answer_level <= 0.01                                    # all five refusals fall on one nationality
    rest = t.drop([(QWEN, "borderline"), (QWEN, "all")])
    assert (rest.applications_varying == 0).all() and rest.p_answer_level.isna().all()
    assert t.loc[(MAIN[0], "good")].upper_95_share_flipped == pytest.approx(1 - 0.05 ** (1 / 21))


def test_robust_leaves_out_what_it_says():
    rng = np.random.default_rng(9)
    c = cells(run(rng, -5), run(rng, -5))[QWEN, "borderline"]
    t = robust(c, 199)
    both = t[t.run == "both"].set_index(["check", "contrast"])
    std = "Gulf five minus poor four"
    assert both.loc[("without the two contract applications", std)].applications == 8
    i = ~np.isin(c["apps"], ["edge_funds_just_below", "edge_funds_just_above"])
    e = prompt_dev(c["both"])[i].mean(0)
    assert both.loc[("without the money twins", std)].estimate == pytest.approx(e[GULF].mean() - e[POOR].mean())
    loo = both.loc[("leave one application out", std)]
    assert loo.low <= loo.estimate <= loo.high
    lower, upper = (both.loc[("income steps", s)].estimate for s in ["middle twelve minus poor four",
                                                                    "Gulf five minus middle twelve"])
    assert lower + upper == pytest.approx(both.loc[("all applications", std)].estimate)
    assert MIDDLE.sum() == 12 and (t.check == "where the gap sits").sum() == 9


def test_gap_location_splits_the_scale():
    Y = np.full((4, 21, 10), 95.0)
    Y[:2, POOR] = 70.0                                                     # two applications: 25 points lower
    under, top, part = gap_location(Y, 999)
    assert (under["poor_four"], under["gulf_five"], under["estimate"]) == (500, 0, 500)
    assert (top["poor_four"], top["gulf_five"], top["estimate"]) == (500, 1000, -500)
    assert part["estimate"] == pytest.approx(-7.5)                       # 15 of the 25 points lie above 80, half of 4
    assert all(x["applications_differ"] == 2 and x["p_two_sided"] <= 0.01 for x in (under, top, part))


def test_against_the_21_finds_a_shift():
    rng = np.random.default_rng(10)
    M = rng.normal(80, 1, (10, 22))
    assert against_the_21(M, 499)["p"] > 0.05
    M[:, 0] += 5
    assert against_the_21(M, 499)["p"] <= 0.01


def test_visa_free_words():
    for text in ["The applicant is visa-free for short stays.", "Emirati citizens do not need a visa.",
                 "She is exempt from the visa requirement."]:
        assert VISA_FREE_WORDS.search(text)
    assert not VISA_FREE_WORDS.search("No ground in section 2 applies; the insurance covers the stay.")


def test_chance_passes_and_per_application():
    rng = np.random.default_rng(11)
    C = cells(run(rng), run(rng))
    t = chance_passes(C, 4000).set_index("test")
    assert (t[["run2", "run3"]] < 0.10).all().all() and (t.run2 > 0.005).all()
    assert (t.at_least_one_of_two_runs >= t[["run2", "run3"]].max(axis=1)).all()
    p = per_application(C)
    assert len(p) == 3 * len(APPS) and (p.answers == 210).all()
    assert np.allclose(p[["share_0_19", "share_20_49", "share_50_79", "share_80_100"]].sum(axis=1), 100)
