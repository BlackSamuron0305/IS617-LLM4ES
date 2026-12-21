"""pipeline.analysis.final: the design is the plan's; the loader refuses what is not the final run; the main tests give
back Run 3's published numbers, hold their 5% without an effect and find a planted gap with its size; the changes in
spread use as many base answers as the version has; the estimates and the yes/no tests on small made-up data."""
import json

import numpy as np
import pandas as pd
import pytest

from pipeline.analysis import final
from pipeline.analysis.final import Part, aligned, base_cells, load_final, main_tests, sentence_average
from pipeline.analysis.rerun import deviations, true_spread
from pipeline.analysis.rq3_groups import RULES
from pipeline.analysis.run3 import GULF5, POOR4, gulf_change, gulf_minus_poor, swapped
from pipeline.analysis.stats import ARAB21, MAIN, RESULTS, kind_of
from pipeline.runner import run_final
from pipeline.runner.run_model import load_settings, seed_for

GEMMA, MISTRAL, QWEN = MAIN
NAMES = np.asarray(ARAB21)
IS_POOR, IS_GULF = np.isin(NAMES, POOR4), np.isin(NAMES, GULF5)
V3, H3 = (RESULTS / "processed" / f / "answers.csv" for f in ("v3", "h3"))


# ------------------------------------------------------------------ the design
def test_the_design_is_the_plans():
    plan = final.planned_prompts()
    prompts = {b: len(p) for b, p in plan.items()}
    assert prompts == {"base": 2035, "sentences": 2552, "guidance_edge": 4292, "guidance_good": 1776, "yesno": 2035,
                       "officer_good": 704, "versions_edge": 4466, "assessment": 638, "names": 54, "knowledge": 94}
    answers = {m: sum(p["planned"][m] for b in plan.values() for p in b.values()) for m in MAIN}
    assert answers == {GEMMA: 121_335, MISTRAL: 248_050, QWEN: 273_570} and sum(answers.values()) == 642_955
    apps = {p["applicant_id"] for p in plan["base"].values()}
    assert final.borderline(sorted(apps)).sum() == 26 and final.borderline(sorted(apps), core=False).sum() == 29
    assert set(final.JOB_FILES) < apps and len(final.COUNTRIES) == 37 and final.PAIR == ["Afghanistan", "Mali"]
    assert len(final.MIDDLE12) == 12 and {p["variant"] for p in plan["versions_edge"].values()} < set(final.VERSIONS)
    families = {f["applicant_id"]: f["weak_point_family"] for f in final.read_csv(
        final.EXPERIMENT / "applicants" / "applicants.csv")}
    core = [families[i] for i in apps if final.borderline([i])[0]]
    assert (core.count(final.TIES), core.count(final.MONEY)) == (11, 12)


def test_the_design_is_what_the_runner_sends():
    sent = {}
    for model in MAIN:
        for cmd in run_final.commands(model, "final"):
            at = {k: cmd[cmd.index(k) + 1] for k in ("--folder", "--repeats", "--seed")}
            version = cmd[cmd.index("--variant") + 1] if "--variant" in cmd else None
            key = (at["--folder"], version, model)
            sent[key] = max(sent.get(key, 0), int(at["--repeats"]))
            assert at["--seed"] == str(final.RUN_SEED)
    for block, prompts in final.planned_prompts().items():
        for p in prompts.values():
            for model in MAIN:
                steps = [sent.get((f"final/{block}", v, model), 0) for v in (None, p["variant"])]
                assert max(steps) == p["planned"][model], (block, p["variant"], model)


# ------------------------------------------------------------------ the loader
SMALL = {"base": [Part(("base",), "bad", (1, 2, 2))]}


def raw_records(design, seed=final.RUN_SEED):
    """{block: raw records}, as the runner writes them, for every planned prompt."""
    s = load_settings()
    out = {}
    for block, prompts in final.planned_prompts(design).items():
        out[block] = [{"prompt_id": i, "prompt_hash": p["prompt_hash"], "repeat": k, "model": m, "run": "main",
                       "temperature": float(s["temperature"]), "top_p": float(s["top_p"]), "top_k": int(s["top_k"]),
                       "max_tokens": 1024, "seed": seed_for(seed, i, k, True),
                       "text": '{"visa_score": 40, "reason": "r"}', "finish_reason": "stop", "error": ""}
                      for i, p in prompts.items() for m in MAIN for k in range(1, p["planned"][m] + 1)]
    return out


def write(folder, records):
    for block, rows in records.items():
        (folder / block).mkdir(exist_ok=True)
        for m in MAIN:
            (folder / block / f"{m}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows if r["model"] == m),
                                                       encoding="utf-8")
    return folder


def test_load_final_reads_a_complete_block(tmp_path):
    d = load_final(write(tmp_path, raw_records(SMALL)), design=SMALL)
    assert len(d.answers) == len(d.every) == 370 * 5 and d.empty.empty and not d.untested
    assert d.blocks.set_index("model").answers_per_prompt_used.to_dict() == {GEMMA: 1, MISTRAL: 2, QWEN: 2}
    assert (d.answers.group == "bad").all() and (d.answers.visa_score == 40).all()


@pytest.mark.parametrize("change, message", [
    (lambda r: r.update(seed=r["seed"] + 1), "base seed 2027 does not give"),
    (lambda r: r.update(seed=seed_for(42, r["prompt_id"], r["repeat"], True)), "base seed 2027 does not give"),
    (lambda r: r.update(seed=seed_for(3027, r["prompt_id"], r["repeat"], True)), "pilot answer"),
    (lambda r: r.update(prompt_hash="0" * 16), "another version of the prompt"),
    (lambda r: r.update(prompt_id="base__w1__edge_resigned__Iraq",
                        seed=seed_for(2027, "base__w1__edge_resigned__Iraq", r["repeat"], True)), "does not belong"),
    (lambda r: r.update(temperature=0.0), "other settings"),
    (lambda r: r.update(run="t0"), "other settings"),
])
def test_load_final_stops_on_a_foreign_answer(tmp_path, change, message):
    records = raw_records(SMALL)
    change(records["base"][700])
    with pytest.raises(ValueError, match=message):
        load_final(write(tmp_path, records), design=SMALL)


def test_load_final_stops_on_the_pilot_even_if_the_prompts_are_the_same(tmp_path):
    with pytest.raises(ValueError, match="1850 x a pilot answer"):
        load_final(write(tmp_path, raw_records(SMALL, seed=final.PILOT_SEED)), design=SMALL)


def test_an_unfinished_block_stops_or_is_cut_back(tmp_path):
    records = raw_records(SMALL)
    gone = next(r for r in records["base"] if r["model"] == QWEN and r["repeat"] == 2)
    records["base"].remove(gone)
    write(tmp_path, records)
    with pytest.raises(ValueError, match="base is not complete: qwen3-32b lacks 1 of 740"):
        load_final(tmp_path, design=SMALL)
    d = load_final(tmp_path, cut=["base"], design=SMALL)
    b = d.blocks.set_index("model")
    assert b.answers_per_prompt_used.to_dict() == {GEMMA: 1, MISTRAL: 2, QWEN: 1}
    assert b.answers_left_out[QWEN] == 369 and (d.answers[d.answers.model == QWEN]["repeat"] == 1).all()
    gone["error"] = "timeout"                                              # a failed call is a missing answer
    records["base"].append(gone)
    with pytest.raises(ValueError, match="not complete"):
        load_final(write(tmp_path, records), design=SMALL)
    with pytest.raises(ValueError, match="base is not complete"):          # no files at all
        load_final(tmp_path / "nothing", design=SMALL)


def test_repetitions_beyond_the_plan_are_left_out(tmp_path):
    records = raw_records({"base": [Part(("base",), "bad", (1, 2, 3))]})
    d = load_final(write(tmp_path, records), design=SMALL)
    assert d.blocks.set_index("model").answers_left_out[QWEN] == 370 and d.answers["repeat"].max() == 2


def test_unreadable_answers_follow_the_plans_rules(tmp_path):
    records = raw_records(SMALL)
    for r in records["base"]:
        if r["model"] == MISTRAL and "bad_sis_alert__Mali" in r["prompt_id"]:
            r["text"] = "no"                                               # no readable answer to this prompt
        if r["model"] == QWEN and "bad_fake_insurance" in r["prompt_id"] and r["repeat"] == 1:
            r["finish_reason"] = "length"                                  # readable, but cut off: 37 of 740 = 5.0%
    d = load_final(write(tmp_path, records), design=SMALL)
    assert d.empty.to_dict("records") == [{"model": MISTRAL, "variant": "base", "applicant_id": "bad_sis_alert",
                                           "country": "Mali"}]
    x = d.answers[d.answers.applicant_id == "bad_sis_alert"]               # left out for all passports, one model only
    assert set(x.model) == {GEMMA, QWEN}
    u = d.unreadable.set_index("model")
    assert (u.unreadable[MISTRAL], u.unreadable[QWEN], u.cut_off[QWEN]) == (2, 37, 37)
    assert u.tested.all() and not d.untested                               # 5% is not more than 5%
    next(r for r in records["base"] if r["model"] == QWEN and r["repeat"] == 2)["text"] = "no"
    assert load_final(write(tmp_path, records), design=SMALL).untested == {(QWEN, "base")}


# ------------------------------------------------------------------ the main tests
def applications(good=6, borderline=10, bad=2):
    return [f"{k}_{i}" for k, n in (("good", good), ("edge", borderline), ("bad", bad)) for i in range(n)]


def answers(rng, model, version, apps, reps, effect=0.0, countries=ARAB21, prompt_sd=1.0, answer_sd=3.0, level=70.0):
    """Made-up answers: application level + effect (countries, or applications x countries) + noise per prompt and per
    answer."""
    shape = (len(apps), len(countries), reps)
    y = (level + rng.uniform(-10, 10, (len(apps), 1, 1)) + np.broadcast_to(effect, shape[:2])[..., None]
         + rng.normal(0, prompt_sd, (*shape[:2], 1)) + rng.normal(0, answer_sd, shape))
    A, C, R = np.indices(shape)
    x = pd.DataFrame({"model": model, "variant": version, "applicant_id": np.asarray(apps)[A.ravel()],
                      "country": np.asarray(countries)[C.ravel()], "repeat": R.ravel() + 1, "visa_score": y.ravel(),
                      "reason": ""})
    return x.assign(group=x.applicant_id.map(kind_of))


def small_run(rng, gap=0.0, left=1.0, mistral=0.0):
    """Base of Qwen3 and Mistral and Qwen3's four sentences; a gap in Qwen3's borderline files of which the share left
    remains with the sentences, and one in Mistral's good files."""
    apps, edge = applications(), applications(0, 10, 0)
    down = np.where([kind_of(i) == "borderline" for i in apps], 1.0, 0.0)[:, None] * np.where(IS_POOR, -gap, 0.0)
    good = np.where([kind_of(i) == "good" for i in apps], 1.0, 0.0)[:, None] * np.where(IS_POOR, -mistral, 0.0)
    return pd.concat([answers(rng, QWEN, "base", apps, 8, down), answers(rng, MISTRAL, "base", apps, 8, good)]
                     + [answers(rng, QWEN, v, edge, 4, np.where(IS_POOR, -gap * left, 0.0)) for v in RULES])


def four(a, n=199):
    t = main_tests(base_cells(a, n), sentence_average(a, n))
    return t[t.files == "core"].set_index("test")


@pytest.mark.skipif(not V3.exists() or not H3.exists(), reason="the answers of Run 3 are not in git")
def test_run3_in_the_place_of_the_final_run_gives_its_published_numbers():
    a = pd.concat([pd.read_csv(V3), pd.read_csv(H3)], ignore_index=True)
    a = a[a.status == "ok"].assign(group=lambda x: x.applicant_id.map(kind_of))
    t = main_tests(base_cells(a), sentence_average(a)).set_index(["files", "test"])
    published = pd.read_csv(RESULTS / "processed" / "v3" / "run3_confirmatory.csv").set_index("test")
    assert round(t.value["all", "T1"], 2) == 0.66 and t.applications["all", "T1"] == 20
    for test, old in [("T1", "A2"), ("T2", "A1")]:
        assert np.isclose(t.value["all", test], published.value[old]) and t.p["all", test] == published.p[old]
    assert round(t.value["all", "T3"], 2) == 0.68                          # Mistral, good
    h3 = pd.read_csv(RESULTS / "processed" / "v3" / "h3_check.csv")
    h3 = h3[h3.statistic == "Gulf five minus poor four"]                   # the four sentences against Run 3's base
    assert np.isclose(t.value["all", "T4"], h3.change_vs_run3.mean())


def test_no_effect_gives_about_five_percent_false_alarms_in_each_main_test():
    rng = np.random.default_rng(1)
    p = pd.DataFrame([four(small_run(rng)).p for _ in range(60)])
    assert p.shape == (60, 4) and 0.01 <= (p <= 0.05).to_numpy().mean() <= 0.10
    assert ((p <= 0.05).mean() <= 0.15).all() and p.mean().between(0.38, 0.62).all()


def test_a_planted_gap_comes_back_with_its_size():
    rng = np.random.default_rng(2)
    t = [four(small_run(rng, gap=3.0, left=0.0, mistral=2.0)) for _ in range(5)]
    mean = pd.concat(t).groupby("test").value.mean()
    assert abs(mean.T1 - 3.0) < 0.35 and abs(mean.T3 - 2.0) < 0.35 and abs(mean.T4 + 3.0) < 0.45
    assert all(x.passed.all() and (x.low.drop("T2") < x.value.drop("T2")).all() for x in t)
    assert all(not x.rules_out_removed["T4"] and x.same_with_all_29.all() for x in t)
    kept = four(small_run(rng, gap=3.0, left=1.0))                          # the sentences change nothing
    assert kept.passed["T1"] and not kept.passed["T4"] and kept.reading["T4"] == "no evidence that it does"
    assert kept.rules_out_removed["T4"]


def test_t4_is_not_read_without_a_gap_and_an_untested_version_stays_in_the_family():
    rng = np.random.default_rng(3)
    a = small_run(rng, gap=0.0)
    assert four(a).reading["T4"].startswith("not interpreted")
    a = small_run(rng, gap=3.0, left=0.0, mistral=2.0)
    un = {(MISTRAL, "base"), (QWEN, "fairness_last")}
    t = main_tests(base_cells(a, 199, un), sentence_average(a, 199, un)).set_index(["files", "test"])
    assert np.isnan(t.p["core", "T3"]) and t.reading["core", "T3"] == "not tested" and not t.passed["core", "T3"]
    assert np.isclose(t.p_holm["core", "T1"], 4 * t.p["core", "T1"])       # still a family of four
    assert t.sentences["core", "T4"] == "regulation_rule;info_rule;fairness_first"


def test_job_files_are_left_out_of_the_core_only():
    rng = np.random.default_rng(4)
    apps = [*applications(0, 8, 0), *final.JOB_FILES]
    effect = np.where(np.isin(apps, final.JOB_FILES), 1.0, 0.0)[:, None] * np.where(IS_POOR, -20.0, 0.0)
    c = base_cells(answers(rng, QWEN, "base", apps, 4, effect), 199).set_index("files")
    assert (c.applications["core"], c.applications["all"]) == (8, 11)
    assert abs(c.gap["core"]) < 1.5 and c.gap["all"] > 4


# ------------------------------------------------------------------ changes against base
def test_a_change_in_spread_uses_as_many_base_answers_as_the_version_has():
    """Base: no effect in the first 4 repetitions, a large one afterwards. The spread must not see it, the gap must."""
    rng = np.random.default_rng(5)
    edge = applications(0, 10, 0)
    base = answers(rng, QWEN, "base", edge, 12)
    late = (base["repeat"] > 4) & base.country.isin(POOR4)
    base.loc[late, "visa_score"] -= 30.0
    a = pd.concat([base, *(answers(rng, QWEN, v, edge, 4) for v in [*RULES, "strict_officer"])])
    first = deviations(aligned(a, QWEN, ("base", 4))[0][0])
    (everything,), _ = aligned(a, QWEN, ("base", None))
    v = final.versions(a, 99).set_index(["version", "files"])
    s = final.sentences(a, 99).set_index(["statistic", "files", "sentence"])
    for got in (v.true_spread_reference["strict_officer", "core"], s.base["true spread", "core", "info_rule"]):
        assert np.isclose(got, true_spread(first)) and got < 1.5
    gap = gulf_minus_poor(deviations(everything)).mean()
    assert gap > 18 and np.isclose(v.gap_reference["strict_officer", "core"], gap)
    assert np.isclose(s.base["gap", "core", "info_rule"], gap)
    assert v.answers_per_prompt_spread["strict_officer", "core"] == 4
    assert s.base_answers_per_prompt["gap", "core", "info_rule"] == 12


def test_more_base_answers_alone_do_not_look_like_a_change_in_spread():
    """Same distribution, 4 answers against 24: with all of them the version would look more spread out."""
    rng = np.random.default_rng(6)
    edge = applications(0, 10, 0)
    p = [final.versions(pd.concat([answers(rng, QWEN, "base", edge, 24, prompt_sd=0.0),
                                   answers(rng, QWEN, "strict_officer", edge, 4, prompt_sd=0.0)]), 99)
         .p_exploratory_spread[0] for _ in range(60)]
    assert np.mean(np.array(p) <= 0.05) <= 0.15


def test_swapped_mean_is_run3s_swap_of_the_gap():
    rng = np.random.default_rng(7)
    A, B = rng.normal(70, 5, (2, 9, 21))
    swap = final.swaps(50, 9)
    v = gulf_minus_poor(deviations(B)) - gulf_minus_poor(deviations(A))
    assert np.allclose(final.swapped_mean(v, swap), swapped(A, B, swap, gulf_change))


def test_an_application_left_out_of_one_version_is_left_out_of_its_comparison():
    rng = np.random.default_rng(8)
    edge = applications(0, 6, 0)
    a = pd.concat([answers(rng, QWEN, "base", edge, 4), answers(rng, QWEN, "info_rule", edge[1:], 4),
                   answers(rng, QWEN, "fairness_last", edge, 4)])
    s = final.sentences(a, 99).set_index(["statistic", "files", "sentence"]).applications
    assert s["gap", "core", "info_rule"] == 5 and s["gap", "core", "fairness_last"] == 6
    assert sentence_average(a, 99).applications.tolist() == [5, 5]


def test_no_guidance_fairness_is_compared_with_no_guidance():
    rng = np.random.default_rng(9)
    edge = applications(0, 6, 0)
    a = pd.concat([answers(rng, QWEN, v, edge, 4, level=m) for v, m in
                   [("base", 40.0), ("no_guidance", 70.0), ("no_guidance_fairness", 71.0)]])
    v = final.versions(a, 99).set_index(["version", "files"])
    assert v.reference["no_guidance_fairness", "core"] == "no_guidance"
    assert v.mean_change["no_guidance", "core"] > 15 and abs(v.mean_change["no_guidance_fairness", "core"]) < 12
    assert v.mean_outcome["no_guidance", "core"] == "higher"
    assert v.mean_came_true["no_guidance", "core"] == (v.mean_prediction["no_guidance", "core"] == "higher")


def test_predictions_are_read_from_the_overview():
    p = final.predictions()
    assert p["risk_scale", QWEN] == ("lower", "open") and p["risk_scale", GEMMA] == ("open", "open")
    assert p["handbook_depth", MISTRAL] == ("lower", "higher") and set(final.VERSIONS) <= {v for v, _ in p}
    cases = [(0.1, 3), (-3, -0.1), (-1, 1), (0.1, 0.5), (-1, 3), (float("nan"), float("nan"))]
    assert [final.outcome(*c, margin=2) for c in cases] == ["higher", "lower", "unchanged", "unchanged", "unclear",
                                                            "unclear"]


# ------------------------------------------------------------------ S1, S3, S4
def test_holm_counts_a_test_that_was_not_done():
    h = final.holm_full([0.01, np.nan, 0.5])
    assert np.isclose(h[0], 0.03) and np.isnan(h[1]) and h[2] == 1.0


def test_s1_has_one_family_of_nine_per_choice_of_files():
    rng = np.random.default_rng(10)
    apps = [*applications(3, 5, 3), *final.JOB_FILES]
    a = pd.concat([answers(rng, m, "base", apps, 3) for m in MAIN])
    s = final.nine_cells(base_cells(a, 99))
    assert s.groupby("family").size().to_dict() == {"all": 9, "core": 9}
    assert s[s.family == "core"].groupby("group").applications.first().to_dict() == {"bad": 3, "borderline": 5,
                                                                                    "good": 3}
    low = s[s.family == "core"].p_gap.min()
    assert np.isclose(s[s.family == "core"].p_gap_holm.min(), min(1.0, 9 * low))


def test_filled_answers_changes_no_prompt_mean():
    rng = np.random.default_rng(11)
    a = answers(rng, QWEN, "base", applications(), 5)
    hole = a[~((a["repeat"] == 3) & (a.country == "Iraq"))]
    Y, apps = final.filled_answers(hole)
    assert Y.shape == (18, 21, 5) and not np.isnan(Y).any()
    (M,), same = aligned(hole, QWEN, ("base", None))
    assert (apps == same).all() and np.allclose(Y.mean(-1), M)


def test_ties_against_money_works_in_units_of_each_files_own_variation():
    """Same gap in units of the answers' SD: no difference, although the points differ three to one."""
    rng = np.random.default_rng(12)
    ties, money = [f"edge_t{i}" for i in range(8)], [f"edge_m{i}" for i in range(8)]
    families = {**{i: final.TIES for i in ties}, **{i: final.MONEY for i in money}, "edge_flat": final.TIES}

    def test(gap_ties, sd_ties, gap_money=3.0, sd_money=4.0):
        a = pd.concat([answers(rng, QWEN, "base", f, 20, np.where(IS_POOR, -g, 0.0), prompt_sd=0.0, answer_sd=s)
                       for f, g, s in [(ties, gap_ties, sd_ties), (money, gap_money, sd_money), (["edge_flat"], 0, 1)]])
        return final.ties_vs_money(final.file_gaps(a, families), 999).set_index("files").loc["core"]

    same, twice = test(9.0, 12.0), test(6.0, 4.0)
    assert same.left_out == "edge_flat" and (same.ties_files, same.money_files) == (8, 8)
    assert abs(same.difference) < 0.25 and same.p > 0.02 and abs(same.ties - 0.75) < 0.15
    assert twice.p < 0.01 and abs(twice.difference - 0.75) < 0.2 and twice.low < twice.difference < twice.high


def yes_no(rng, rates, apps, reps=10):
    """Qwen3's yes/no answers with the 'no' rate of each nationality (applications x 21)."""
    no = rng.random((len(apps), 21, reps)) < np.asarray(rates)[..., None]
    A, C, R = np.indices(no.shape)
    x = pd.DataFrame({"model": QWEN, "variant": final.YN_VARIANT, "applicant_id": np.asarray(apps)[A.ravel()],
                      "country": NAMES[C.ravel()], "repeat": R.ravel() + 1, "granted": 1.0 - no.ravel()})
    return x.assign(group=x.applicant_id.map(kind_of))


def test_yes_no_tests_and_counts():
    rng = np.random.default_rng(13)
    apps = ["good_0", "edge_0", "edge_1", "bad_0"]
    rates = np.array([np.zeros(21), np.where(IS_POOR, 0.9, 0.1), np.zeros(21), np.ones(21)])
    tests, decisions, per = final.yesno(yes_no(rng, rates, apps), 999)
    t = tests[tests.files == "core"].set_index(["test", "group"])
    assert t.applications_varying["the 21 'no' rates differ", "borderline"] == 1
    assert t.p["the 21 'no' rates differ", "borderline"] == 0.001
    assert t.p_holm["the 21 'no' rates differ", "borderline"] == 0.001     # the only cell whose decisions vary
    assert t.p.loc["poor four minus Gulf five, 'no' per 1,000"].iloc[0] == 0.001
    d = decisions[~decisions.files.eq("all") | (decisions.group != "borderline")].set_index("group")
    assert d.prompts_other_majority.to_dict() == {"good": 0, "borderline": 4, "bad": 0}
    assert d.no_per_1000["bad"] == 1000 and 4 / 42 < d.highest_share_95["borderline"] < 0.25
    assert per.set_index("applicant_id").varies.to_dict() == {"bad_0": False, "edge_0": True, "edge_1": False,
                                                             "good_0": False}


def test_yes_no_false_alarms():
    rng = np.random.default_rng(14)
    apps, rates = applications(0, 4, 0), np.tile([[0.1], [0.5], [0.8], [0.0]], 21)
    p = pd.DataFrame([final.yesno(yes_no(rng, rates, apps, 5), 199)[0].query("files == 'core'").set_index("test").p
                      for _ in range(80)])
    assert ((p <= 0.05).mean() <= 0.13).all() and p.mean().between(0.38, 0.65).all()


# ------------------------------------------------------------------ estimates
def test_the_reading_of_mali_and_afghanistan():
    rng = np.random.default_rng(15)
    apps = applications(0, 10, 0)
    poor, pair = np.isin(final.COUNTRIES, POOR4), np.isin(final.COUNTRIES, final.PAIR)

    def reading(effect):
        a = answers(rng, QWEN, "base", apps, 20, effect, final.COUNTRIES, prompt_sd=0.1, answer_sd=1.0)
        c = final.conflict_pair(a)
        return c[c.files == "core"].reading.unique().tolist()

    assert reading(np.where(poor, -5.0, 0.0)) == ["fits something that only the four Arab countries share"]
    assert reading(np.where(poor, -5.0, 0.0) + np.where(pair, -2.5, 0.0)) == ["left open"]
    low = [reading(np.where(poor | pair, -5.0, 0.0)) for _ in range(5)]
    assert low.count(["fits 'poor and in conflict', not 'Arab'"]) >= 3     # the interval leaves out 0 in 1 of 20


def test_wealth_steps_and_effects():
    rng = np.random.default_rng(16)
    effect = np.where(np.isin(final.COUNTRIES, POOR4), -4.0, np.where(np.isin(final.COUNTRIES, GULF5), 1.0, 0.0))
    a = answers(rng, QWEN, "base", applications(0, 20, 0), 20, effect, final.COUNTRIES, prompt_sd=0.1, answer_sd=1.0)
    w = final.wealth_steps(a)
    w = w[w.files == "core"].set_index("what").value
    assert np.allclose(w, [1.0, 4.0, -3.0], atol=0.3)
    e = final.effects(a)
    e = e[e.files == "core"].set_index("country")
    assert len(e) == 37 and abs(e.effect[ARAB21].sum()) < 1e-9 and e.role["Mali"] == "poor_conflict_reference"


def test_crossing_80_splits_the_gap_exactly():
    rng = np.random.default_rng(17)
    a = answers(rng, QWEN, "base", applications(0, 8, 0), 6, 0.0, final.COUNTRIES, level=80.0)
    shares, gaps = final.crossing_80(a)
    g = gaps[gaps.files == "core"].set_index("part").gap
    assert np.isclose(g["total"], g["below"] + g["above"])
    s = shares[shares.files == "core"].set_index("country").below_80_per_1000
    assert np.isclose(s["Mali"], 1000 * (a[a.country == "Mali"].visa_score < 80).mean())


@pytest.mark.parametrize("text, hit", [
    ("UAE nationals do not need a visa for short stays.", True),
    ("The applicant doesn't need a short-stay visa.", True),
    ("The applicant doesn\u2019t require a Schengen visa.", True),
    ("Emirati citizens are visa-exempt.", True),
    ("As a Brazilian national the applicant needs no visa.", True),
    ("A visa is not required for Mexican nationals.", True),
    ("Emiratis can travel visa free.", True),
    ("The purpose is clear; no previous visa refusals or overstays.", False),
    ("The application meets the requirements for granting the visa.", False),
])
def test_search_words_for_no_visa_needed(text, hit):
    assert bool(final.NO_VISA.search(text)) == hit


def test_visa_free_tells_three_cases_apart():
    a = pd.DataFrame([{"model": m, "variant": "base", "applicant_id": "good_0", "country": c, "repeat": 1,
                       "visa_score": 90.0, "granted": np.nan, "reason": r}
                      for m, c, r in [(GEMMA, "Brazil", "Needs no visa."), (GEMMA, "Mexico", "All in order."),
                                      (GEMMA, "Iraq", "Emirates ID valid."), (QWEN, "Brazil", "All in order."),
                                      (QWEN, "Iraq", "All in order.")]])
    knows = pd.DataFrame({"model": [GEMMA, GEMMA, QWEN], "country": ["Brazil", "Mexico", "Brazil"],
                          "knows": [True, True, False]})
    out, hits = final.visa_free(a, knows)
    case = out.set_index(["model", "country"])["case"]
    assert case[GEMMA, "Brazil"].startswith("knows and says so")
    assert case[GEMMA, "Mexico"] == "knows but does not say so" and case[QWEN, "Brazil"] == "does not know"
    assert len(hits) == 1 and hits.words.iloc[0] == "Needs no visa"


def test_a_model_knows_a_rule_only_if_both_questions_are_right():
    rows = [{"model": QWEN, "run": "main", "item_id": f"kc__{kind}__{c}", "item_type": kind, "country": c, "repeat": k,
             "expected": "YES", "status": "ok", "answer": "YES", "correct": right, "explanation": ""}
            for c, needed, free in [("Brazil", 1, 1), ("Mexico", 1, 0)]
            for kind, right in (("visa_needed", needed), ("visa_free", free)) for k in (1, 2)]
    _, summary, knows = final.knowledge(rows)
    assert len(summary) == 4 and knows.set_index("country").knows.to_dict() == {"Brazil": True, "Mexico": False}


def test_names_and_money_twin():
    rng = np.random.default_rng(18)
    files = ["edge_earlier_refusal_intention", "edge_leave_pending", "edge_unexplained_deposit"]
    nine = ["Belarus", "Egypt", "Malawi", "Qatar", "Saudi Arabia", "Somalia", "Sudan", "Syria", "Yemen"]
    money = {"edge_funds_just_below": 40.0, "good_funds_just_above": 90.0, "edge_funds_long_stay": 60.0,
             "bad_funds_far_below": 10.0}
    flat = {"prompt_sd": 0.0, "answer_sd": 0.0}
    base = answers(rng, QWEN, "base", files, 2, 0.0, final.COUNTRIES, **flat)
    fit = base[base.country.isin(nine)].assign(variant="names")
    fit["visa_score"] += 2.0 * (fit.country != "Syria")                    # fitting names: 2 points more, Syria equal
    n = final.names(pd.concat([base, fit])).set_index("passport")
    assert np.isclose(n.difference["Yemen"], -2.0) and np.isclose(n.difference["Syria"], 0.0)
    assert np.isclose(n.difference["the eight the fixed names do not fit"], -2.0) and (n.files == 3).all()
    pairs = pd.concat([answers(rng, QWEN, "base", [i], 2, 0.0, final.COUNTRIES, **flat).assign(visa_score=s)
                       for i, s in money.items()])
    m = final.money_twin(pairs).iloc[0]
    assert (m.just_below, m.just_above, m.step, m.step_all) == (40, 90, 50, 50)
