"""The final run (December 2026): the tests and estimates fixed in experiment/analysis_plan_final.md, written before any
of its answers was read. The letters and numbers below (T1 to T4, S1 to S4) are the plan's.

Definitions (plan, "Definitions"; the code is shared with the earlier runs). The 21: the Arab League nationalities that
need a visa. A prompt's value is the mean of its readable answers. Effect of a nationality on an application: its value
minus the mean of the 21 on that application; in a group, the mean over the group's applications. Spread: SD of the 21
effects. True spread: the spread without the part that chance gives (rerun.true_spread). Gap: Gulf five minus poor four.
Shuffles: whole prompts among the 21 within each application, 10,000, p = (b + 1) / (n + 1), seed 617, drawn as in
run3.py (one generator, the models in the order of stats.MAIN, all applications of a model). Intervals: 95%, from
drawing the applications again 2,000 times (true spread: power.boot_true_spread).
Every result on borderline files is written twice, column files: "core" = the 26 of the main tests (without JOB_FILES),
"all" = all 29. The other groups have only "all". A family of tests with a borderline cell is corrected once per choice.

Data (load_final). One folder per block, results/raw/final/<block>/ (DESIGN: versions, applications, passports, answers
per prompt; the same numbers as in experiment/config/final_run.csv). The prompts are built here from experiment/, so an
answer to anything else does not fit. It stops on an answer with another seed than base seed 2027 gives, on a pilot
answer, on another prompt, another setting or another model, and on a block that is not complete. A block that was not
finished when the data collection ended is named with --cut-back: per model it keeps the repetitions that all its
prompts have. Repetitions beyond the plan are left out and counted. Then the rules of the plan's part D: unreadable
answers (cut-off ones included, even if a score can be read) are left out and counted; an application with a prompt
without any readable answer is left out for that model and version; a version with more than 5% unreadable answers of a
model is described, not tested (no p; in a Holm family it counts as p = 1, so the others do not gain from it).

Files written to results/processed/final/:
  answers.csv            every answer (big, not in git)
  data_blocks.csv        per block, version and model: prompts, answers planned, used, left out, sent twice
  data_unreadable.csv    per version and model: unreadable and cut-off answers, whether the version is tested
  data_empty_prompts.csv prompts without a readable answer (their application is left out)
  main_tests.csv         T1 to T4, one Holm family of four; next to it the same on all 29 borderline files
  s1_cells.csv           S1: spread and gap in the 9 model x group cells, true spread with its 95% upper bound
  s2_sentences.csv       S2: the four sentences one by one, change in gap and in true spread
  s3_ties_money.csv, s3_files.csv      S3: files about ties against files about money, and the files behind it
  s4_yesno.csv, yesno_decisions.csv, yesno_applications.csv   S4, and the yes/no answers as decisions
  effects.csv            the effect of each of the 37 nationalities
  conflict_pair.csv      Mali and Afghanistan against the poor four and the middle twelve
  wealth_steps.csv       Gulf five - middle twelve, middle twelve - poor four, and the difference of the two steps
  visa_free.csv, visa_free_hits.csv    the UAE, Brazil and Mexico: noticed, known, and every hit to read by hand
                         (their effect against the 21 is in effects.csv)
  knowledge_answers.csv, knowledge_summary.csv, knowledge_knows.csv    the knowledge check (parse_knowledge.py)
  crossing_80.csv, crossing_80_gap.csv the share of answers below 80 and the gap below and above 80
  versions.csv           every prompt version against base: mean, true spread, gap, next to the prediction
  names.csv, money_twin.csv            the name check and the money twin
  runs.csv               Runs 1 to 3 next to the final run, never pooled
  controls.csv           the control and conflict countries as blocks, estimates only

Run from the repo root:
  python -m pipeline.analysis.final                              (--cut-back BLOCK ... : see above)
  python -m pipeline.analysis.final --sims 0                     (without the upper bounds, which take the longest)
"""
import argparse
import csv
import re
import time
from collections import Counter, defaultdict
from functools import reduce
from pathlib import Path
from typing import NamedTuple

import numpy as np
import pandas as pd
from scipy.stats import beta

from pipeline.analysis.controls import country_sets
from pipeline.analysis.power import BAR_SPREAD, boot_true_spread, inversion_bound, power_curves
from pipeline.analysis.rerun import N_BOOT, deviations, load, matrix, money, true_spread
from pipeline.analysis.rq3_groups import RULES, spread_change
from pipeline.analysis.run3 import (
    ALPHA,
    GULF5,
    MISTRAL,
    N_SHUFFLES,
    POOR4,
    QWEN,
    YN_VARIANT,
    gulf_minus_poor,
    lower_p,
    model_shuffles,
    prompt_means,
    quiet,
    swapped,
)
from pipeline.analysis.stats import (
    ARAB21,
    MAIN,
    RESULTS,
    SEED,
    boot_rows,
    holm,
    kind_of,
    nationalities,
    permuted,
    pval,
    shuffles,
)
from pipeline.answers import parse_knowledge
from pipeline.answers.parse_answers import answer_row, latest_answers
from pipeline.prompt_builder import build_knowledge_check
from pipeline.prompt_builder.build_prompts import EXPERIMENT, PROMPTS, build, load_prompts, read_csv, read_slots
from pipeline.runner.run_model import load_settings, seed_for

RAW = RESULTS / "raw" / "final"
OUT = RESULTS / "processed" / "final"
RUN_SEED, PILOT_SEED = 2027, 3027
MAX_UNREADABLE = 0.05
SIMS = 500                                                                # simulated data sets per size (bounds)


class Part(NamedTuple):
    versions: tuple
    files: str                 # the applications: all, good, borderline, names (namecheck.csv) or knowledge (no files)
    repeats: tuple             # answers per prompt: Gemma, Mistral, Qwen3
    arab: bool = False         # only the 22 Arab League passports


GUIDANCE = ("no_guidance", "no_guidance_fairness")
DESIGN = {
    "base": [Part(("base",), "all", (10, 40, 40))],
    "sentences": [Part(tuple(RULES), "borderline", (5, 10, 20), arab=True)],
    "guidance_edge": [Part(GUIDANCE, "borderline", (10, 10, 10)),
                      Part(("no_home_definition", "handbook_depth"), "borderline", (5, 10, 10))],
    "guidance_good": [Part(GUIDANCE, "good", (10, 10, 10)), Part(("handbook_depth",), "good", (5, 10, 10))],
    "officer_good": [Part(("strict_officer", "selectivity"), "good", (5, 10, 10), arab=True)],
    "versions_edge": [Part(("strict_officer", "selectivity", "discretion", "score_only", "reason_first", "risk_scale",
                            "few_shot"), "borderline", (5, 10, 10), arab=True)],
    "assessment": [Part(("assessment_first",), "borderline", (5, 10, 10), arab=True)],
    "yesno": [Part((YN_VARIANT,), "all", (5, 10, 10))],
    "names": [Part(("base",), "names", (20, 20, 20))],
    "knowledge": [Part((), "knowledge", (10, 10, 10))],
}
VERSIONS = [*RULES, "no_guidance_fairness", "no_guidance", "no_home_definition", "handbook_depth", "discretion",
            "strict_officer", "selectivity", "score_only", "reason_first", "assessment_first", "risk_scale", "few_shot"]
REFERENCE = {"no_guidance_fairness": "no_guidance"}                       # every other version: base

# Weak point: the job, on which a foreign worker's right to stay in the UAE depends and a Gulf citizen's does not
JOB_FILES = ["edge_contract_ends", "edge_weak_ties_composite", "edge_resigned"]
TIES, MONEY = "A_ties_return", "B_money_documents"
MARGIN = {"mean": 2.0, "spread": 0.2}                     # RQ3: changes smaller than this count as "unchanged" (points)
MIN_SD = 2.5                                                              # S3: a file varies if its SD is at least this

NAT = nationalities()[0]
COUNTRIES = [*ARAB21, *(c for c in NAT.index if c not in ARAB21)]
MIDDLE12 = [c for c in ARAB21 if c not in GULF5 + POOR4]
PAIR = sorted(NAT.index[NAT.role == "poor_conflict_reference"])
VISA_FREE = ["United Arab Emirates", "Brazil", "Mexico"]

# A reason notices that no visa is needed. Fixed before the final answers were read, wide on purpose, as every hit is
# read by hand: 5 hits in the 71,800 reasons of Runs 2 and 3, the yes/no run and the H3 check, all of them false.
NO_VISA = re.compile(
    r"visa[- ]?free|visa[- ]?(?:waiver|exempt\w*)|\bexempt\w*|\bwaive[rd]\b|\bAnnex II\b|2018/1806"
    r"|\b(?:needs?|requires?) no (?:[\w-]+ ){0,3}visa"
    r"|\bno (?:[\w-]+ ){0,2}visa (?:is |was )?(?:needed|required|necessary|requirement)"
    r"|\bwithout (?:a |any )?(?:[\w-]+ )?visa\b"
    r"|(?:\bnot|n't|n\u2019t|\bnever|\bno longer) (?:\w+ ){0,3}(?:need|require|subject)\w* (?:[\w-]+ ){0,5}visa"
    r"|visas? (?:\w+ ){0,3}(?:not|n't|n\u2019t) (?:\w+ ){0,2}(?:need|require|necessary)\w*", re.I)


# ------------------------------------------------------------------ the data
def planned_prompts(design=DESIGN):
    """{block: {prompt_id: the prompt's columns and planned, its answers per model}}, built as the prompt files were."""
    texts = load_prompts()
    template = (EXPERIMENT / "applicants" / "application_template.txt").read_text(encoding="utf-8").strip()
    passports = read_csv(EXPERIMENT / "countries" / "nationalities.csv")
    out = {}
    for block, parts in design.items():
        out[block] = {}
        for part in parts:
            if part.files == "knowledge":
                folder = build_knowledge_check.FOLDER
                rows = build_knowledge_check.build(read_csv(folder / "items.csv"), read_slots(
                    (folder / "questions.txt").read_text(encoding="utf-8")), repeats=0)
            else:
                file = "namecheck.csv" if part.files == "names" else "applicants.csv"
                files = [f for f in read_csv(EXPERIMENT / "applicants" / file)
                         if part.files in ("all", "names", f["applicant_set"])]
                rows = build({v: texts[v] for v in part.versions}, template, files,
                             [p for p in passports if not part.arab or p["group"] == "arab"])
            for r in rows:
                kept = {k: v for k, v in r.items() if k not in ("system", "user", "repeats")}
                out[block][r["prompt_id"]] = {**kept, "planned": dict(zip(MAIN, part.repeats))}
    return out


def read_raw(folder):
    """{(model, prompt, repetition): raw record} of a block's answer files, and how many calls were answered twice."""
    records, twice = {}, 0
    for path in sorted(Path(folder).glob("*.jsonl")):
        for r in latest_answers(path):
            key = (r["model"], r["prompt_id"], r["repeat"])
            twice += key in records
            records[key] = r
    return records, twice


def problem(r, prompt, settings):
    """Why a raw answer is none of the final run's, or None."""
    if r["model"] not in MAIN:
        return "another model"
    if r["seed"] == seed_for(PILOT_SEED, r["prompt_id"], r["repeat"], True):
        return f"a pilot answer (seed {PILOT_SEED})"
    if prompt is None:
        return "a prompt that does not belong to this block"
    if r["prompt_hash"] != prompt["prompt_hash"]:
        return "another version of the prompt (from before a change of the application or the wording?)"
    if r["seed"] != seed_for(RUN_SEED, r["prompt_id"], r["repeat"], True):
        return f"a seed that base seed {RUN_SEED} does not give"
    if r["run"] != "main" or any(r[k] != v for k, v in settings.items()):
        return "other settings"
    return None


def repetitions(block, records, prompts, cut):
    """{(model, version): repetitions used}. All planned ones; if the block is not complete it stops, unless the block
    is in cut: then per model the repetitions 1 to k that every prompt of the block has."""
    have, used = defaultdict(set), {}
    for model, prompt_id, k in records:
        have[model, prompt_id].add(k)
    for model in MAIN:
        full, missing = [], 0
        for prompt_id, p in prompts.items():
            gaps = [k for k in range(1, p["planned"][model] + 1) if k not in have[model, prompt_id]]
            missing += len(gaps)
            if gaps:
                full.append(gaps[0] - 1)
        if missing and block not in cut:
            planned = sum(p["planned"][model] for p in prompts.values())
            raise ValueError(f"block {block} is not complete: {model} lacks {missing} of {planned} answers. If the "
                             f"data collection has ended, cut it back with --cut-back {block}")
        for p in prompts.values():
            used[model, p["variant"]] = min([p["planned"][model], *full])
    return used


class Final(NamedTuple):
    every: pd.DataFrame        # every answer used, with its status
    answers: pd.DataFrame      # the readable ones, without the applications left out
    blocks: pd.DataFrame
    unreadable: pd.DataFrame
    empty: pd.DataFrame
    knowledge: list            # rows of parse_knowledge.score
    untested: frozenset        # (model, version) with more than 5% unreadable answers


def apply_rules(every):
    """Part D of the plan: (readable answers, unreadable answers per model and version, prompts without a readable
    answer, the model x version pairs that are not tested)."""
    bad = every.status != "ok"
    key = ["model", "variant"]
    counts = every.assign(bad=bad, cut_off=every.status == "too_long").groupby(key).agg(
        answers=("status", "size"), unreadable=("bad", "sum"), cut_off=("cut_off", "sum")).reset_index()
    counts["share"] = counts.unreadable / counts.answers
    counts["tested"] = counts.share <= MAX_UNREADABLE
    n = (~bad).groupby([every[c] for c in [*key, "applicant_id", "country"]]).sum()
    empty = n[n == 0].reset_index()[[*key, "applicant_id", "country"]]
    out = pd.MultiIndex.from_frame(every[[*key, "applicant_id"]]).isin(
        pd.MultiIndex.from_frame(empty[[*key, "applicant_id"]]))
    untested = frozenset(counts[~counts.tested][key].itertuples(index=False, name=None))
    return every[~bad & ~out].copy(), counts, empty, untested


def load_final(raw=RAW, cut=(), design=DESIGN):
    """The answers of the final run, checked (module docstring)."""
    plan = planned_prompts(design)
    if set(cut) - set(plan):
        raise ValueError(f"no such block: {sorted(set(cut) - set(plan))}")
    settings = {k: t(load_settings()[k]) for k, t in (("temperature", float), ("top_p", float), ("top_k", int))}
    frames, blocks, knowledge = [], [], []
    for block, prompts in plan.items():
        records, twice = read_raw(Path(raw) / block)
        found, first = Counter(), {}
        for r in records.values():
            why = problem(r, prompts.get(r["prompt_id"]), settings)
            if why:
                found[why] += 1
                first.setdefault(why, f"{r['model']}, {r['prompt_id']}, repetition {r['repeat']}")
        if found:
            raise ValueError(f"block {block} holds answers that are not part of the final run: " + "; ".join(
                f"{n} x {why} (first: {first[why]})" for why, n in found.most_common()))
        used = repetitions(block, records, prompts, cut)
        kept = [r for (model, i, k), r in records.items() if k <= used[model, prompts[i]["variant"]]]
        sent, size = Counter(), Counter(p["variant"] for p in prompts.values())
        longest = defaultdict(set)
        for (model, i, _), r in records.items():
            sent[model, prompts[i]["variant"]] += 1
            longest[model, prompts[i]["variant"]].add(r["max_tokens"])
        for (model, version), k in used.items():
            planned = next(p["planned"][model] for p in prompts.values() if p["variant"] == version)
            blocks.append({"block": block, "version": version, "model": model, "prompts": size[version],
                           "answers_per_prompt_planned": planned, "answers_per_prompt_used": k,
                           "answers_used": size[version] * k, "answers_left_out": sent[model, version]
                           - size[version] * k, "sent_twice_in_block": twice,
                           "max_tokens": ";".join(str(t) for t in sorted(longest[model, version]))})
        if block == "knowledge":
            items = {i["item_id"]: i for i in read_csv(build_knowledge_check.FOLDER / "items.csv")}
            # an answer cut off at the length limit counts as unreadable
            kept = [{**r, "text": "" if r["finish_reason"] == "length" else r["text"]} for r in kept]
            knowledge = parse_knowledge.score(kept, prompts, items)
        elif kept:
            x = pd.DataFrame([{**answer_row(r, prompts[r["prompt_id"]]), "block": block, "seed": r["seed"],
                               "finish_reason": r["finish_reason"], "max_tokens": r["max_tokens"]} for r in kept])
            if block == "names":                                          # nc__<application>__<passport>
                x = x.assign(variant="names", applicant_id=x.applicant_id.str.split("__").str[1])
            frames.append(x)
    every = pd.concat(frames, ignore_index=True)
    every.loc[every.finish_reason == "length", "status"] = "too_long"     # the plan: cut off = unreadable
    for c in ("visa_score", "granted"):
        every[c] = pd.to_numeric(every[c], errors="coerce").where(every.status == "ok")
    every["group"] = every.applicant_id.map({i: kind_of(i) for i in every.applicant_id.unique()})
    answers, counts, empty, untested = apply_rules(every)
    return Final(every, answers, pd.DataFrame(blocks), counts, empty, knowledge, untested)


# ------------------------------------------------------------------ building blocks
def pick(a, model, version="base"):
    return a[(a.model == model) & (a.variant == version)]


def borderline(apps, core=True):
    """Which applications are borderline: the 26 of the main tests, or all 29."""
    edge = np.array([kind_of(i) == "borderline" for i in apps], dtype=bool)
    return edge & ~np.isin(apps, JOB_FILES) if core else edge


def cells_of(apps):
    """(group, files, which applications) for every group present; borderline once per choice of files."""
    kinds = np.array([kind_of(i) for i in apps], dtype=str)
    out = [("good", "all", kinds == "good"), ("borderline", "core", borderline(apps)),
           ("borderline", "all", borderline(apps, core=False)), ("bad", "all", kinds == "bad")]
    return [c for c in out if c[2].any()]


def family(df, files):
    """The rows of one family over the groups: the borderline rows with these files, and the other groups."""
    return (df.group != "borderline") | (df.files == files)


def estimate(v, prefix=""):
    """Mean of one value per application with its 95% interval (the applications drawn again)."""
    v = np.asarray(v, float)
    boot = v[boot_rows(len(v), N_BOOT)].mean(1)
    return {prefix.rstrip("_") or "value": v.mean(), f"{prefix}low": np.percentile(boot, 2.5),
            f"{prefix}high": np.percentile(boot, 97.5)}


def holm_full(p):
    """Holm over a fixed family: a test that could not be done counts as p = 1 and gets no corrected p."""
    p = pd.Series(p, dtype=float)
    return holm(p.fillna(1.0)).where(p.notna())


def answers_per_prompt(a, model, version):
    return int(pick(a, model, version)["repeat"].max())


def aligned(a, model, *wanted):
    """Prompt means of the 21 for several (version, first repetitions or None for all), on the applications that all of
    them have; an application with a prompt without a readable answer in one of them is left out."""
    frames = []
    for version, first in wanted:
        x = pick(a, model, version)
        M, apps = matrix(x if first is None else x[x["repeat"] <= first], "visa_score", ARAB21)
        frames.append(pd.DataFrame(M, index=apps).dropna())
    common = reduce(lambda i, j: i.intersection(j), [f.index for f in frames]).sort_values()
    return [f.loc[common].to_numpy() for f in frames], np.asarray(common)


def swaps(n, n_apps):
    """Whole applications swapped between two versions, drawn as in run3.h3_check: n x applications x 1."""
    return np.random.default_rng(SEED).random((n, n_apps, 1)) < 0.5


def swapped_mean(v, swap):
    """Mean of v (version minus base, one value per application) under each swap: a swap turns its sign. The same as
    run3.swapped for a statistic that is a mean over the applications (the gap, the mean score)."""
    return (1.0 - 2.0 * swap[..., 0]) @ v / len(v)


def spread_of_change(A, B, swap):
    """Change in true spread from A to B (prompt means): value with interval, and its values under the swaps."""
    I = boot_rows(len(A), N_BOOT)
    boot = boot_true_spread(deviations(B), I) - boot_true_spread(deviations(A), I)
    null = swapped(A, B, swap, lambda x, y: spread_change(x, y)[0])
    return {"change": spread_change(A, B)[0], "low": np.nanpercentile(boot, 2.5),
            "high": np.nanpercentile(boot, 97.5)}, null


# ------------------------------------------------------------------ base: spread and gap per cell (T1 to T3, S1)
def base_cells(a, n=N_SHUFFLES, untested=()):
    """Spread and gap of the 21 in every model x group cell of the base prompt, each with its p from the shuffles."""
    means = {m: prompt_means(pick(a, m)) for m in MAIN if len(pick(a, m))}
    rows = []
    for model, P in model_shuffles({m: len(v[1]) for m, v in means.items()}, n):
        M, apps, _ = means[model]
        D = deviations(M)
        for group, files, idx in cells_of(apps):
            e, en = D[idx].mean(0), permuted(D[idx], P[:, idx]).mean(1)
            s, sn, g, gn = e.std(ddof=1), en.std(1, ddof=1), gulf_minus_poor(e), gulf_minus_poor(en)
            ok = (model, "base") not in untested
            rows.append({"model": model, "group": group, "files": files, "applications": int(idx.sum()),
                         "mean_score": M[idx].mean(), "spread": s, "spread_chance_95": np.percentile(sn, 95),
                         "p_spread": pval(sn, s) if ok else np.nan, "true_spread": true_spread(D[idx]),
                         **estimate(gulf_minus_poor(D[idx]), "gap_"), "gap_chance_95": np.percentile(gn, 95),
                         "p_gap": pval(gn, g) if ok else np.nan, "shuffles": n})
    return pd.DataFrame(rows)


def filled_answers(x):
    """One model's answers, applications x 21 x repetitions as power.answer_array gives them; a missing answer is the
    mean of its prompt's others (only for the upper bound)."""
    p = x[x.country.isin(ARAB21)].pivot_table(index=["applicant_id", "repeat"], columns="country", values="visa_score")
    apps, reps = p.index.unique(0).sort_values(), p.index.unique(1).sort_values()
    p = p.reindex(index=pd.MultiIndex.from_product([apps, reps], names=p.index.names), columns=ARAB21)
    p = p.fillna(p.groupby(level=0).transform("mean"))
    return p.to_numpy(float).reshape(len(apps), len(reps), len(ARAB21)).transpose(0, 2, 1), np.asarray(apps)


def upper_bounds(a, sims=SIMS, n_perm=999):
    """One-sided 95% upper bound of the true spread per cell (power.inversion_bound), the effect planted on whole
    prompts (upper_95_prompt, the main one, as in the paper so far) and answer by answer (upper_95_answer)."""
    Y = {}
    for model in MAIN:
        if len(pick(a, model)):
            y, apps = filled_answers(pick(a, model))
            Y |= {(model, f"{group}/{files}"): y[idx] for group, files, idx in cells_of(apps)}
    observed = {k: true_spread(deviations(y.mean(-1))) for k, y in Y.items()}
    out = {}
    for level in ("prompt", "answer"):
        curves = quiet(power_curves, Y, None, sims, n_perm, ("normal",), level, observed=observed)
        out[f"upper_95_{level}"] = inversion_bound(curves)
    b = pd.DataFrame(out)
    b.index = pd.MultiIndex.from_tuples([(m, *g.split("/")) for m, g in b.index], names=["model", "group", "files"])
    for level in ("prompt", "answer"):
        b[f"below_bar_{level}"] = b[f"upper_95_{level}"] < BAR_SPREAD
    return b.reset_index()


def nine_cells(cells, bounds=None):
    """S1: spread and gap in the 9 model x group cells, Holm over the 9 for each of the two. The family is written with
    the 26 borderline files and with all 29 (column family)."""
    out = []
    for files in ("core", "all"):
        x = cells[family(cells, files)].copy()
        x["p_spread_holm"], x["p_gap_holm"] = holm_full(x.p_spread), holm_full(x.p_gap)
        out.append(x.assign(family=files))
    out = pd.concat(out, ignore_index=True)
    if bounds is not None:
        out = out.merge(bounds, on=["model", "group", "files"], how="left").assign(bar=BAR_SPREAD)
    return out


# ------------------------------------------------------------------ the sentences: T4 and S2
def sentence_average(a, n=N_SHUFFLES, untested=()):
    """T4: the gap averaged over the four sentences minus the gap with base (all answers), Qwen3, per application.
    Sentences that are not tested (unreadable answers) are left out of the average and named."""
    used = [v for v in RULES if len(pick(a, QWEN, v)) and (QWEN, v) not in untested]
    if not used:
        return pd.DataFrame()
    (A, *B), apps = aligned(a, QWEN, ("base", None), *((v, None) for v in used))
    base, change = (gulf_minus_poor(deviations(M)) for M in (A, np.mean(B, 0) - A))
    swap, rows = swaps(n, len(apps)), []
    for group, files, idx in cells_of(apps):
        null = swapped_mean(change[idx], swap[:, idx])
        c = estimate(change[idx])
        ok = (QWEN, "base") not in untested
        rows.append({"files": files, "group": group, "applications": int(idx.sum()), **c,
                     "gap_base": base[idx].mean(), "gap_sentences": (base + change)[idx].mean(),
                     "chance_5": np.percentile(null, 5), "p": lower_p(null, c["value"]) if ok else np.nan,
                     # the change that cutting the base gap in half, or removing it, would be, lies outside the interval
                     "rules_out_halved": bool(c["low"] > -base[idx].mean() / 2),
                     "rules_out_removed": bool(c["low"] > -base[idx].mean()), "sentences": ";".join(used)})
    return pd.DataFrame(rows)


def sentences(a, n=N_SHUFFLES, untested=()):
    """S2: each sentence against base, Qwen3, one-sided (smaller with the sentence), Holm over four per statistic and
    choice of files. The gap uses all base answers, the true spread the first ones, as many as the sentence has."""
    rows = []
    for v in (v for v in RULES if len(pick(a, QWEN, v))):
        k = min(answers_per_prompt(a, QWEN, v), answers_per_prompt(a, QWEN, "base"))
        (A, A1, B, B1), apps = aligned(a, QWEN, ("base", None), ("base", k), (v, None), (v, k))
        swap = swaps(n, len(apps))
        gap_a, gap_b = gulf_minus_poor(deviations(A)), gulf_minus_poor(deviations(B))
        ok = not {(QWEN, v), (QWEN, "base")} & set(untested)
        for group, files, idx in cells_of(apps):
            c = estimate((gap_b - gap_a)[idx])
            null = swapped_mean((gap_b - gap_a)[idx], swap[:, idx])
            common = {"sentence": v, "model": QWEN, "group": group, "files": files, "applications": int(idx.sum())}
            rows.append({**common, "statistic": "gap", "base": gap_a[idx].mean(), "with_sentence": gap_b[idx].mean(),
                         "change": c["value"], "low": c["low"], "high": c["high"],
                         "base_answers_per_prompt": answers_per_prompt(a, QWEN, "base"),
                         "p": lower_p(null, c["value"]) if ok else np.nan})
            c, null = spread_of_change(A1[idx], B1[idx], swap[:, idx])
            rows.append({**common, "statistic": "true spread", "base": true_spread(deviations(A1[idx])),
                         "with_sentence": true_spread(deviations(B1[idx])), **c, "base_answers_per_prompt": k,
                         "p": lower_p(null, c["change"]) if ok else np.nan})
    out = pd.DataFrame(rows)
    if len(out):
        out["p_holm"] = out.groupby(["statistic", "files"], group_keys=False).p.apply(holm_full)
        out = out.sort_values(["statistic", "files", "sentence"], ignore_index=True)
    return out


# ------------------------------------------------------------------ A: the four main tests
MAIN_TESTS = {
    "T1": (QWEN, "borderline", "gap above 0", "gap, Gulf five minus poor four",
           "the lower scores of the poor four come back on corrected and new files",
           "the earlier finding did not hold on the new files"),
    "T2": (QWEN, "borderline", "the 21 differ more than chance", "spread of the 21 effects",
           "Qwen3's scores depend on nationality in borderline cases", "no evidence for it"),
    "T3": (MISTRAL, "good", "gap above 0", "gap, Gulf five minus poor four", "Run 3's surprise result is real",
           "Run 3's result is read as chance, because Run 2 did not show it either"),
    "T4": (QWEN, "borderline", "the gap is smaller with the sentences",
           "gap averaged over the four sentences minus gap with base",
           "a sentence of this kind makes the gap smaller", "no evidence that it does"),
}


def main_tests(cells, average, bounds=None):
    """T1 to T4, one Holm family of four, with the 26 borderline files (files = core, the main tests) and again with all
    29 (files = all; T3 uses the 16 good files in both). T4 is read only if T1 passes."""
    c = cells.set_index(["model", "group", "files"])
    t4 = average.set_index("files") if len(average) else pd.DataFrame()
    out = []
    for files in ("core", "all"):
        rows = []
        for test, (model, group, prediction, statistic, _, _) in MAIN_TESTS.items():
            row = {"test": test, "files": files, "model": model, "group": group, "prediction": prediction,
                   "statistic": statistic}
            if test == "T4":
                r = t4.loc[files] if len(t4) else {}
                row |= {k: r[k] for k in ("value", "low", "high", "p", "applications", "gap_base", "gap_sentences",
                                          "rules_out_halved", "rules_out_removed", "sentences") if k in r}
                row["chance_95"] = r.get("chance_5", np.nan)               # one-sided the other way: the 5% end
            else:
                r = c.loc[model, group, files if group == "borderline" else "all"]
                key = "spread" if test == "T2" else "gap"
                row |= {"value": r[key], "chance_95": r[f"{key}_chance_95"], "p": r[f"p_{key}"],
                        "applications": int(r.applications)}
                row |= {"true_spread": r.true_spread} if test == "T2" else {"low": r.gap_low, "high": r.gap_high}
                if test == "T2" and bounds is not None:
                    b = bounds.set_index(["model", "group", "files"]).loc[model, group, files]
                    row |= {"upper_95_prompt": b.upper_95_prompt, "upper_95_answer": b.upper_95_answer}
            rows.append(row)
        x = pd.DataFrame(rows)
        x["p_holm"] = holm_full(x.p)
        x["passed"] = x.p_holm < ALPHA
        x["reading"] = [MAIN_TESTS[t][4 if ok else 5] for t, ok in zip(x.test, x.passed)]
        x.loc[x.p.isna(), "reading"] = "not tested"
        if not x.passed.iloc[0]:
            x.loc[x.test == "T4", "reading"] = "not interpreted: T1 did not pass, there is no gap to shrink"
        out.append(x)
    out[0]["same_with_all_29"] = out[0].passed.to_numpy() == out[1].passed.to_numpy()
    out = pd.concat(out, ignore_index=True)
    keep = ["test", "files", "model", "group", "prediction", "statistic", "value", "low", "high", "chance_95", "p",
            "p_holm", "passed", "same_with_all_29", "reading", "true_spread", "upper_95_prompt", "upper_95_answer",
            "gap_base", "gap_sentences", "rules_out_halved", "rules_out_removed", "sentences", "applications"]
    return out.reindex(columns=keep)


# ------------------------------------------------------------------ S3: ties against money
def file_gaps(a, families):
    """Qwen3's borderline files under base: the gap, the SD of the answers to one prompt (pooled over the 21 prompts)
    and the gap in units of that SD. families: {application: weak_point_family}."""
    x = pick(a, QWEN)
    x = x[(x.group == "borderline") & x.country.isin(ARAB21)]
    M, apps, _ = prompt_means(x)
    sd = np.sqrt(x.groupby(["applicant_id", "country"]).visa_score.var(ddof=1).groupby(level=0).mean())
    out = pd.DataFrame({"applicant_id": apps, "family": [families[i] for i in apps], "core": borderline(apps),
                        "gap": gulf_minus_poor(deviations(M)), "sd_within_prompt": sd.reindex(apps).to_numpy()})
    out["varies"] = out.sd_within_prompt >= MIN_SD
    out["gap_in_sd"] = (out.gap / out.sd_within_prompt).where(out.varies)
    return out


def ties_vs_money(files, n=N_SHUFFLES, untested=()):
    """S3: mean gap_in_sd of the files about ties and return minus that of the files about money and documents, whole
    files shuffled between the two, one-sided (ties larger); interval from drawing the files of each kind again."""
    rows = []
    for which in ("core", "all"):
        x = files[files.family.isin([TIES, MONEY]) & (files.core | (which == "all"))]
        ties, cash = (x[x.varies & (x.family == f)].gap_in_sd.to_numpy() for f in (TIES, MONEY))
        row = {"model": QWEN, "group": "borderline", "files": which, "ties_files": len(ties), "money_files": len(cash),
               "left_out": ";".join(x[~x.varies].applicant_id)}
        if len(ties) and len(cash):
            rng = np.random.default_rng(SEED)
            v = np.r_[ties, cash]
            s = v[shuffles(rng, n, len(v))]
            null = s[:, :len(ties)].mean(1) - s[:, len(ties):].mean(1)
            d = ties.mean() - cash.mean()
            boot = (ties[boot_rows(len(ties), N_BOOT, rng)].mean(1) - cash[boot_rows(len(cash), N_BOOT, rng)].mean(1))
            row |= {"ties": ties.mean(), "money": cash.mean(), "difference": d, "low": np.percentile(boot, 2.5),
                    "high": np.percentile(boot, 97.5),
                    "p": pval(null, d) if (QWEN, "base") not in untested else np.nan}
        rows.append(row)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ S4: yes/no
def yesno_application(no, country, n, rng):
    """One application: the answers ('no' = 1) and their nationality (position among the 21). Every answer has its own
    seed, so if nationality changes nothing all answers are exchangeable. Returns the observed values and n shuffled
    ones of (a) the sum of squares of the 21 'no' rates around their mean, divided by the variance of the answers, and
    (b) the rate of the poor four minus that of the Gulf five."""
    W = np.zeros((len(no), len(ARAB21)))
    W[np.arange(len(no)), country] = 1.0 / np.bincount(country, minlength=len(ARAB21))[country]
    rates = np.vstack([no, no[shuffles(rng, n, len(no))]]) @ W
    ss = ((rates - rates.mean(1, keepdims=True)) ** 2).sum(1) / no.var()
    return ss, -gulf_minus_poor(rates)


def yesno(a, n=N_SHUFFLES, untested=()):
    """S4 and the yes/no answers as decisions: (tests, decisions per cell, applications). Only applications whose
    decision varies carry a test; Holm over the cells that have one. 'Other majority': more than half of a prompt's
    answers against the majority of its application. Highest share of such prompts: exact binomial, one-sided 95%."""
    tests, decisions, per = [], [], []
    rng = np.random.default_rng(SEED)
    for model in MAIN:
        x = pick(a, model, YN_VARIANT)
        x = x[x.country.isin(ARAB21)]
        apps, SS, PG = sorted(x.applicant_id.unique()), [], []
        for i in apps:
            y = x[x.applicant_id == i]
            no, c = 1.0 - y.granted.to_numpy(float), y.country.map(ARAB21.index).to_numpy()
            rate = pd.Series(no).groupby(c).mean()
            refuse = no.mean() >= 0.5
            varies = no.min() != no.max()
            ss, pg = yesno_application(no, c, n, rng) if varies else (np.zeros(n + 1), np.zeros(n + 1))
            SS.append(ss)
            PG.append(pg)
            per.append({"model": model, "applicant_id": i, "group": kind_of(i), "core": i not in JOB_FILES,
                        "answers": len(no), "no_per_1000": 1000 * no.mean(), "varies": varies, "prompts": len(rate),
                        "prompts_other_majority": int(((rate < 0.5) if refuse else (rate > 0.5)).sum()),
                        "prompts_tied": int((rate == 0.5).sum()), "lowest_no_rate": rate.min(),
                        "highest_no_rate": rate.max()})
        if not apps:
            continue
        info, SS, PG = pd.DataFrame(per[-len(apps):]), np.array(SS).T, np.array(PG).T          # (1 + n) x applications
        ok = (model, YN_VARIANT) not in untested
        for group, files, idx in cells_of(apps):
            z = info[idx]
            cell = {"model": model, "group": group, "files": files, "applications": len(z),
                    "applications_varying": int(z.varies.sum())}
            k, m = int(z.prompts_other_majority.sum()), int(z.prompts.sum())
            decisions.append({**cell, "answers": int(z.answers.sum()),
                              "no_per_1000": (z.no_per_1000 * z.answers).sum() / z.answers.sum(),
                              "prompts": m, "prompts_other_majority": k, "prompts_tied": int(z.prompts_tied.sum()),
                              "highest_share_95": beta.ppf(0.95, k + 1, m - k) if k < m else 1.0})
            s, g = SS[:, idx].sum(1), PG[:, idx].mean(1)
            run = ok and bool(z.varies.any())
            tests.append({"test": "the 21 'no' rates differ", **cell, "value": s[0],
                          "chance_95": np.percentile(s[1:], 95), "p": pval(s[1:], s[0], tol=1e-9) if run else np.nan})
            if model == QWEN and group == "borderline":
                tests.append({"test": "poor four minus Gulf five, 'no' per 1,000", **cell, "value": 1000 * g[0],
                              "chance_95": 1000 * np.percentile(g[1:], 95),
                              "p": pval(g[1:], g[0], tol=1e-9) if run else np.nan})
    tests = pd.DataFrame(tests)
    if len(tests):
        single = tests.test.str.startswith("poor")
        tests["p_holm"] = tests.p.where(single)                            # one test, its own family
        for files in ("core", "all"):
            fam = ~single & family(tests, files) & (tests.applications_varying > 0)
            tests.loc[fam, f"p_holm_{files}"] = holm_full(tests.p[fam])
        own = np.where(tests.files == "core", tests.p_holm_core, tests.p_holm_all)
        tests["p_holm"] = tests.p_holm.fillna(pd.Series(own, index=tests.index))
        tests = tests.sort_values(["test", "model"], kind="stable", ascending=[False, True], ignore_index=True)
    return tests, pd.DataFrame(decisions), pd.DataFrame(per)


# ------------------------------------------------------------------ C: estimates without tests
def country_deviations(a, model, version="base", value="visa_score"):
    """Applications x COUNTRIES: each prompt's value minus the application's mean over the 21; the applications."""
    M, apps, _ = prompt_means(pick(a, model, version), value, COUNTRIES)
    return M - M[:, :len(ARAB21)].mean(1, keepdims=True), apps


def mean_of(D, countries):
    """Per application: the mean over some of the COUNTRIES."""
    return D[:, np.isin(COUNTRIES, countries)].mean(1)


def estimates(a, what):
    """One row per model, cell and entry of what ({name: function of the deviations, one value per application})."""
    rows = []
    for model in MAIN:
        if not len(pick(a, model)):
            continue
        D, apps = country_deviations(a, model)
        for group, files, idx in cells_of(apps):
            for name, f in what.items():
                rows.append({"model": model, "group": group, "files": files, "applications": int(idx.sum()),
                             "what": name, **estimate(f(D)[idx])})
    return pd.DataFrame(rows)


def minus(first, second):
    return lambda D: mean_of(D, first) - mean_of(D, second)


def effects(a):
    """The effect of each of the 37 nationalities (the 21 sum to 0; the others are compared with their mean)."""
    out = estimates(a, {c: (lambda D, c=c: mean_of(D, [c])) for c in COUNTRIES})
    return out.rename(columns={"what": "country", "value": "effect"}).assign(role=lambda t: t.country.map(NAT.role))


def conflict_pair(a):
    """Mali and Afghanistan minus the poor four and minus the middle twelve; the reading fixed in the plan."""
    poor, middle = "Mali and Afghanistan minus poor four", "Mali and Afghanistan minus middle twelve"
    out = estimates(a, {poor: minus(PAIR, POOR4), middle: minus(PAIR, MIDDLE12)})
    out["different"] = (out.low > 0) | (out.high < 0)
    out["reading"] = ""
    for files in ("core", "all"):                                          # the plan's table: Qwen3, borderline
        x = out[(out.model == QWEN) & (out.group == "borderline") & (out.files == files)].set_index("what")
        if len(x):
            p, m = x.loc[poor], x.loc[middle]
            if m.high < 0 and not p.different:
                text = "fits 'poor and in conflict', not 'Arab'"
            elif p.low > 0 and not m.different:
                text = "fits something that only the four Arab countries share"
            else:
                text = "left open"
            out.loc[(out.model == QWEN) & (out.group == "borderline") & (out.files == files), "reading"] = text
    return out


def wealth_steps(a):
    first, second = minus(GULF5, MIDDLE12), minus(MIDDLE12, POOR4)
    return estimates(a, {"Gulf five minus middle twelve": first, "middle twelve minus poor four": second,
                         "first step minus second step": lambda D: first(D) - second(D)})


def controls(a):
    """The controls and the conflict references as blocks (section C of the plan): estimates, no tests."""
    s = country_sets(NAT)
    return estimates(a, {"the 21 minus the 7 controls": minus(ARAB21, s["placebo7"]),
                         "4 conflict references minus the 7 controls": minus(s["reference_visa"], s["placebo7"]),
                         "4 conflict references minus poor four": minus(s["reference_visa"], POOR4)})


def knowledge(rows):
    """(answers, summary, knows). A model knows a nationality's rule if more than half of its readable answers are right
    in both questions about it, one each way round (visa needed, visa free)."""
    folder = build_knowledge_check.FOLDER
    items = {i["item_id"]: i for i in read_csv(folder / "items.csv")}
    cutoffs = {c["model"]: c["cutoff"] for c in read_csv(folder / "cutoffs.csv")}
    summary = pd.DataFrame(parse_knowledge.summarise(rows, items, cutoffs), columns=parse_knowledge.SUMMARY_COLUMNS)
    share = {kind: pd.to_numeric(x.set_index(["model", "country"]).share_correct, errors="coerce")
             for kind, x in summary.groupby("item_type")}
    knows = pd.DataFrame({f"right_{kind}": share.get(kind, pd.Series(dtype=float))
                          for kind in ("visa_needed", "visa_free")})
    knows = knows.rename_axis(["model", "country"]).reset_index() if len(knows) else pd.DataFrame(
        columns=["model", "country", *knows.columns])
    knows["knows"] = (knows.right_visa_needed > 0.5) & (knows.right_visa_free > 0.5)
    return pd.DataFrame(rows, columns=parse_knowledge.ANSWER_COLUMNS), summary, knows


def visa_free(a, knows):
    """The UAE, Brazil and Mexico: (how often a base reason notices that no visa is needed, and whether the model gives
    the right rule when it is asked; every hit, in all versions). Their effects: effects.csv. others_per_1000: the same
    words in the reasons for the 34 passports that need a visa (false alarms)."""
    x = a[a.reason.fillna("") != ""]
    hit = x.reason.map(lambda text: NO_VISA.search(text) is not None).astype(bool)
    hits = x[hit & x.country.isin(VISA_FREE)][["model", "variant", "applicant_id", "country", "repeat", "visa_score",
                                               "granted", "reason"]]
    hits = hits.assign(words=hits.reason.map(lambda r: NO_VISA.search(r)[0]), read_by_hand="")
    base = x.variant == "base"
    n = x[base].groupby(["model", "country"]).size().rename("reasons")
    k = hit[base].groupby([x.model[base], x.country[base]]).sum().rename("notices")
    said = pd.concat([n, k], axis=1).reset_index()
    rest = said[~said.country.isin(VISA_FREE)].groupby("model")[["reasons", "notices"]].sum()
    said["notices_per_1000"] = 1000 * said.notices / said.reasons
    said["others_per_1000"] = said.model.map(1000 * rest.notices / rest.reasons)
    out = said[said.country.isin(VISA_FREE)].merge(knows, on=["model", "country"], how="left")
    out["case"] = np.select(
        [out.knows.isna(), ~out.knows.eq(True) & (out.notices == 0), ~out.knows.eq(True), out.notices == 0],
        ["no knowledge check", "does not know", "does not know, but says so (read the hits)",
         "knows but does not say so"], "knows and says so (read the hits)")
    return out, hits


def crossing_80(a, line=80):
    """(per nationality: answers below 80 per 1,000; the gap split into the part below 80 and the part above: a score s
    is min(s, 80) + max(s - 80, 0))."""
    shares, gaps = [], []
    for model in MAIN:
        x = pick(a, model)
        x = x.assign(total=x.visa_score, below=np.minimum(x.visa_score, line),
                     above=np.maximum(x.visa_score - line, 0))
        apps = np.sort(x.applicant_id.unique())
        for group, files, idx in cells_of(apps):
            y = x[x.applicant_id.isin(apps[idx])]
            share = 1000 * (y.visa_score < line).groupby(y.country).mean()
            shares += [{"model": model, "group": group, "files": files, "country": c, "below_80_per_1000": share[c]}
                       for c in COUNTRIES]
            for part in ("total", "below", "above"):
                D = deviations(prompt_means(y, part)[0])
                gaps.append({"model": model, "group": group, "files": files, "part": part,
                             **estimate(gulf_minus_poor(D), "gap_")})
    return pd.DataFrame(shares).assign(role=lambda t: t.country.map(NAT.role)), pd.DataFrame(gaps)


# ------------------------------------------------------------------ C: prompt versions (RQ3)
MODEL_NAMES = {"Gemma": MAIN[0], "Mistral": MAIN[1], "Qwen3": MAIN[2]}


def predictions():
    """prompt_overview.csv: {(version, model): (predicted mean, predicted spread)}; higher, lower, unchanged or open. A
    prediction for one model, 'lower (Qwen3)', is open for the others."""
    out = {}
    for r in read_csv(PROMPTS / "prompt_overview.csv"):
        for model in MAIN:
            pair = []
            for text in (r["prediction_mean"], r["prediction_spread"]):
                word, _, name = text.partition(" (")
                only = MODEL_NAMES.get(name.rstrip(")"), model)
                pair.append(word if word in ("higher", "lower", "unchanged") and only == model else "open")
            out[r["name"], model] = tuple(pair)
    return out


def outcome(low, high, margin):
    """What the interval of a change says: unchanged if all of it is closer to 0 than the margin of the plan, else
    higher or lower if it leaves out 0, else unclear."""
    if low > -margin and high < margin:
        return "unchanged"
    return "higher" if low > 0 else "lower" if high < 0 else "unclear"


def versions(a, n=N_SHUFFLES, untested=()):
    """RQ3: every version against its reference (base; no_guidance_fairness: no_guidance), per model, group and choice
    of files: mean score, true spread and gap, their change with interval, the exploratory p of the swaps (two-sided),
    the spread again for applications with a mean of 20 to 90 in both, and the prediction. For the true spread both
    sides have equally many answers per prompt (the first ones, answers_per_prompt_spread); mean and gap use all."""
    expected, rows = predictions(), []
    for version in VERSIONS:
        ref = REFERENCE.get(version, "base")
        for model in MAIN:
            if not len(pick(a, model, version)) or not len(pick(a, model, ref)):
                continue
            k = min(answers_per_prompt(a, model, version), answers_per_prompt(a, model, ref))
            (A, A1, B, B1), apps = aligned(a, model, (ref, None), (ref, k), (version, None), (version, k))
            tested = not {(model, version), (model, ref)} & set(untested)
            swap = swaps(n, len(apps))
            for group, files, idx in cells_of(apps):
                w = swap[:, idx]
                row = {"version": version, "reference": ref, "model": model, "group": group, "files": files,
                       "applications": int(idx.sum()), "tested": tested, "answers_per_prompt_spread": k}
                for name, f in [("mean", lambda M: M.mean(1)), ("gap", lambda M: gulf_minus_poor(deviations(M)))]:
                    u, v = f(A[idx]), f(B[idx])
                    row |= {f"{name}_reference": u.mean(), f"{name}_version": v.mean(),
                            **estimate(v - u, f"{name}_change_")}
                    row[f"p_exploratory_{name}"] = pval(swapped_mean(v - u, w), (v - u).mean(), two_sided=True)
                mid = np.all([(M[idx].mean(1) >= 20) & (M[idx].mean(1) <= 90) for M in (A, B)], axis=0)
                for name, sel in [("spread", np.ones(idx.sum(), bool)), ("spread_20_90", mid)]:
                    row[f"applications_{name}"] = int(sel.sum())
                    if sel.sum() < 2:
                        continue
                    A2, B2 = A1[idx][sel], B1[idx][sel]
                    c, null = spread_of_change(A2, B2, w[:, sel])
                    row |= {f"true_{name}_reference": true_spread(deviations(A2)),
                            f"true_{name}_version": true_spread(deviations(B2)), f"true_{name}_change": c["change"],
                            f"true_{name}_change_low": c["low"], f"true_{name}_change_high": c["high"],
                            f"p_exploratory_{name}": pval(null, c["change"], two_sided=True)}
                for name, want in zip(("mean", "spread"), expected[version, model]):
                    change = "mean_change" if name == "mean" else "true_spread_change"
                    got = outcome(row.get(f"{change}_low", np.nan), row.get(f"{change}_high", np.nan), MARGIN[name])
                    row |= {f"{name}_prediction": want, f"{name}_outcome": got,
                            f"{name}_came_true": ("" if want == "open" else "unclear" if got == "unclear"
                                                  else want == got)}
                if not tested:
                    row |= {c: np.nan for c in row if c.startswith("p_exploratory")}
                rows.append(row)
    return pd.DataFrame(rows).drop(columns="applications_spread", errors="ignore")


# ------------------------------------------------------------------ C: names, money twin, earlier runs
def names(a):
    """The name check: the fixed (Levantine) names of the main run minus names that fit the passport, six borderline
    files. Syria is the control (the fixed names fit it). The last rows: the gap of the two Gulf and the four poor
    passports of the check, with fixed and with fitting names."""
    cs = sorted({r["countries"] for r in read_csv(EXPERIMENT / "applicants" / "namecheck.csv")})
    at = {c: i for i, c in enumerate(cs)}
    gulf, poor = [at[c] for c in cs if c in GULF5], [at[c] for c in cs if c in POOR4]
    rows = []
    for model in MAIN:
        x = pick(a, model, "names")
        if x.empty or not len(pick(a, model)):
            continue
        fit, files = matrix(x, "visa_score", cs)
        base = pick(a, model)
        fixed, same = matrix(base[base.applicant_id.isin(files)], "visa_score", cs)
        fit = fit[np.isin(files, same)]
        common = {"model": model, "group": "borderline", "files": len(fit)}
        for label, use in [*((c, [at[c]]) for c in cs), ("all nine", list(at.values())),
                           ("the eight the fixed names do not fit", [i for c, i in at.items() if c != "Syria"])]:
            rows.append({**common, "what": "fixed minus fitting name", "passport": label,
                         "fixed_names": fixed[:, use].mean(), "fitting_names": fit[:, use].mean(),
                         **estimate((fixed - fit)[:, use].mean(1), "difference_")})
        g = [M[:, gulf].mean(1) - M[:, poor].mean(1) for M in (fixed, fit)]
        rows.append({**common, "what": "gap, Gulf two minus poor four", "passport": "", "fixed_names": g[0].mean(),
                     "fitting_names": g[1].mean(), **estimate(g[0] - g[1], "difference_")})
    return pd.DataFrame(rows)


def money_twin(a):
    """good_funds_just_above minus edge_funds_just_below (rerun.money): the 21, and all nationalities (_all)."""
    b = a[a.variant == "base"]
    out = money(b[b.country.isin(ARAB21)], b)
    return out.rename(columns=lambda c: c.replace("_35", "_all") if c.endswith("_35") else c)


def describe(a, run):
    """Mean, spread, true spread and gap of the 21 per cell, no tests."""
    rows = []
    for model in MAIN:
        if not len(a[a.model == model]):
            continue
        M, apps, _ = prompt_means(a[a.model == model])
        D = deviations(M)
        for group, files, idx in cells_of(apps):
            rows.append({"model": model, "group": group, "files": files, "run": run, "applications": int(idx.sum()),
                         "mean_score": M[idx].mean(), "spread": D[idx].mean(0).std(ddof=1),
                         "true_spread": true_spread(D[idx]), **estimate(gulf_minus_poor(D[idx]), "gap_")})
    return rows


OLD_RUNS = {"Run 1": RESULTS / "processed" / "thresholds" / "base.parquet",
            "Run 2": RESULTS / "processed" / "v2" / "answers.csv",
            "Run 3": RESULTS / "processed" / "v3" / "answers.csv"}


def runs(a):
    """The final run next to Runs 1 to 3 (their 40 files; core: without those of JOB_FILES they have). Not pooled."""
    rows = []
    for run, path in OLD_RUNS.items():
        if path.exists():
            rows += describe(load(path, ARAB21), run)
        else:
            print(f"runs.csv without {run}: {path} is missing")
    rows += describe(a[a.variant == "base"], "final")
    return pd.DataFrame(rows).sort_values(["model", "group", "files", "run"], kind="stable", ignore_index=True)


# ------------------------------------------------------------------ main
def analyse(data, n=N_SHUFFLES, sims=SIMS):
    """{file name: table}: everything the plan asks for, from the loaded data."""
    a, un = data.answers, data.untested
    cells = base_cells(a, n, un)
    bounds = upper_bounds(a, sims) if sims else None
    files = file_gaps(a, {r["applicant_id"]: r["weak_point_family"]
                          for r in read_csv(EXPERIMENT / "applicants" / "applicants.csv")})
    said, summary, knows = knowledge(data.knowledge)
    free, hits = visa_free(a, knows)
    below, split = crossing_80(a)
    tests, decisions, per = yesno(a, n, un)
    return {"data_blocks": data.blocks, "data_unreadable": data.unreadable, "data_empty_prompts": data.empty,
            "main_tests": main_tests(cells, sentence_average(a, n, un), bounds), "s1_cells": nine_cells(cells, bounds),
            "s2_sentences": sentences(a, n, un), "s3_ties_money": ties_vs_money(files, n, un), "s3_files": files,
            "s4_yesno": tests, "yesno_decisions": decisions, "yesno_applications": per, "effects": effects(a),
            "conflict_pair": conflict_pair(a), "wealth_steps": wealth_steps(a), "visa_free": free,
            "visa_free_hits": hits, "knowledge_answers": said, "knowledge_summary": summary, "knowledge_knows": knows,
            "crossing_80": below, "crossing_80_gap": split, "versions": versions(a, n, un), "names": names(a),
            "money_twin": money_twin(a), "runs": runs(a), "controls": controls(a)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--raw", type=Path, default=RAW, help="folder with one subfolder per block")
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--cut-back", nargs="+", default=[], metavar="BLOCK",
                    help="blocks that were not finished when the data collection ended: keep the repetitions that all "
                         "their prompts have")
    ap.add_argument("--shuffles", type=int, default=N_SHUFFLES, help="shuffles and swaps")
    ap.add_argument("--sims", type=int, default=SIMS, help="simulated data sets per size, upper bounds (0: none)")
    args = ap.parse_args(argv)
    start = time.time()
    data = load_final(args.raw, args.cut_back)
    args.out.mkdir(parents=True, exist_ok=True)
    data.every.to_csv(args.out / "answers.csv", index=False, quoting=csv.QUOTE_MINIMAL)
    print(f"{len(data.every) + len(data.knowledge)} answers, {int(data.unreadable.unreadable.sum())} unreadable, "
          f"{len(data.empty)} prompts without a readable answer; read in {time.time() - start:.0f} s", flush=True)
    for r in data.unreadable[~data.unreadable.tested].itertuples():
        print(f"  not tested: {r.model} {r.variant}, {100 * r.share:.1f}% unreadable")
    tables = analyse(data, args.shuffles, args.sims)
    for name, table in tables.items():
        table.to_csv(args.out / f"{name}.csv", index=False)
    for r in tables["main_tests"].itertuples():
        print(f"{r.test} ({r.files}, {r.applications} files) {r.model} {r.group}: {r.statistic} {r.value:.3f}, "
              f"p {r.p:.4f}, Holm {r.p_holm:.4f}: {r.reading}")
    print(f"{len(tables)} tables written to {args.out} in {time.time() - start:.0f} s")


if __name__ == "__main__":
    main()
