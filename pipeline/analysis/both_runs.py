"""Runs 2 and 3 together: the same 1,400 base prompts per model, answered five times in each run with different
seeds, so ten answers per prompt.

"Both runs together" is a DESCRIPTION, not a test fixed in advance: experiment/analysis_plan_run3.md allows estimates
over both runs without tests. The p values given here for both runs are exploratory. Run 2 suggested the result for
Qwen3 32B and Run 3 is part of the pool, so they are no independent evidence. The tests fixed in advance are in
run3.py (run3_confirmatory.csv), the Run 2 tests in rerun.py. The runs sent identical prompts: together they measure
the same applications more precisely, they do not add applications.

Definitions as in rerun.py: the unit is the prompt (one application with one nationality), its value the mean of its
answers (ten for both runs, which stay one unit in every shuffle); effect = mean over a group's applications of
prompt minus the application's mean over the 21; spread = SD of the 21 effects; chance = the 21 labels shuffled
among the prompts of each application; true spread = the spread with the chance part removed; p = (b + 1) / (n + 1);
seed 617. Gulf five: Bahrain, Kuwait, Oman, Qatar, Saudi Arabia; poor four: Somalia, Sudan, Syria, Yemen; the other
twelve of the 21 are the middle-income nationalities. Intervals: 95%, applications resampled (rerun.N_BOOT resamples,
the same as in rerun_wealth.csv, so the Run 2 and Run 3 intervals equal the ones there and in run3_table.csv).

Writes to results/processed/both/ (group = kind of application: good, borderline, bad):

  cells.csv            per model and group, both runs together: mean score, spread, chance spread, true spread, its
                       one-sided 95% upper bound (upper_bound; bound_se = its simulation error), the share of data
                       sets with a real 5-point gap of the least favourable shape (one nationality +2.5, one -2.5)
                       that would give an estimate as small as ours, the spread p and the one-sided p of Gulf five
                       minus poor four (100,000 shuffles, Holm over nine), that difference with its interval; and for
                       each run alone the mean score, the true spread and the difference with its interval (their p
                       values: rerun_gaps.csv, rerun_wealth.csv, run3_table.csv).
  effects.csv          per model, group and nationality: the effect in Run 2, in Run 3 and in both, the interval for
                       both, the rank (1 = lowest) and chance_95_*: 95% of whole-prompt shuffles leave a single
                       nationality within plus or minus this many points (the same for all 21, as under chance the 21
                       are interchangeable; not corrected for looking at 21 of them).
  h3_power.csv         how often the H3 check (run3.py, part C) would find a smaller true spread: Qwen3 borderline
                       answers with the labels shuffled, bell-shaped effects planted in the base arm and `ratio` times
                       the same effects in the sentence arm, whole applications swapped, one-sided; at alpha .05 and at
                       the first Holm step over four (.05 / 4).
  yn_flips.csv         the yes/no run per model and group ('all' = the three groups): applications whose decision
                       varies at all among the 105 answers of the 21, prompts whose majority decision differs from
                       the application's, with a one-sided 95% upper bound (Clopper-Pearson), and an answer-level test
                       on the varying applications: every answer has its own seed, so if nationality does not matter
                       the 105 answers of an application are interchangeable. (The plan's test D2 shuffles
                       whole prompts within each application; where at most one application varies, a shuffle only
                       reorders the 21 rates, so D2 cannot reject there.)
  robust.csv           Qwen3 32B borderline, Gulf five minus poor four and related contrasts, leaving out
                       applications or nationalities (robust), and where the gap sits on the scale: answers under 80,
                       at 95 or more, and the part of the gap above 80 (gap_location).
  visa_free.csv        the UAE, Brazil and Mexico, whose nationals need no Schengen visa: how many reasons say or hint
                       so (word rules find candidates, every candidate was read by hand: VISA_FREE_READ), and the mean
                       score minus the mean of the 21 (shuffles over the 22 nationalities, two-sided, Holm over the
                       27 rows of a run). visa_free_hits.csv: the candidates with their texts.
  chance_passes.csv    with no nationality effect anywhere, the probability that at least one of the nine cells
                       passes Holm in one run and in at least one of two runs.
  per_application.csv  per model and application (both runs, the 21, 210 answers): mean score, share of answers per
                       band of the guidance, the most common score and its share, Gulf five minus poor four.
  per_kind.csv         one line per model and group from per_application.csv.

Run from the repo root (about two minutes; --quick for a smoke test):  python -m pipeline.analysis.both_runs
Reads results/processed/v2/answers.csv, v3/answers.csv, h3/answers.csv and yn/answers.csv.
"""
import argparse
import re
import time
import zlib
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import beta, rankdata

from pipeline.analysis.exploratory import plant, two_extremes
from pipeline.analysis.power import BAR_SPREAD, answer_array, crossing, effects_for, inject, shuffled
from pipeline.analysis.rerun import N_BOOT, chance_var, deviations, load, true_spread
from pipeline.analysis.rq3_groups import spread_change
from pipeline.analysis.run3 import CELLS, GULF5, POOR4, QWEN, gulf_minus_poor, lower_p, main_rows, yn_answers
from pipeline.analysis.stats import (
    ARAB21,
    MAIN,
    RESULTS,
    SEED,
    boot_rows,
    holm,
    kind_of,
    permuted,
    pval,
    shuffles,
)

PROCESSED = RESULTS / "processed"
OUT = PROCESSED / "both"
RUNS = ["run2", "run3", "both"]
NAMES = np.asarray(ARAB21)
GULF, POOR = np.isin(NAMES, GULF5), np.isin(NAMES, POOR4)
MIDDLE = ~GULF & ~POOR
# The members of the 21 in high or extreme conflict (ACLED, December 2025) that are not low-income.
CONFLICT_NOT_POOR = ["Iraq", "Lebanon", "Palestine"]
INCOME = np.select([GULF, POOR], ["Gulf five", "poor four"], "middle twelve")
VISA_FREE = ["United Arab Emirates", "Brazil", "Mexico"]
BAND_LINES = [(0, 20), (20, 50), (50, 80), (80, 101)]
N_TEST, N_SHUFFLES, CHUNK = 100_000, 10_000, 10_000
GRID = [0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0, 1.25, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0]


# ------------------------------------------------------------------ data
def cells(a2, a3, countries=ARAB21):
    """{(model, group): {"run2", "run3", "both": scores (applications x nationalities x answers), "apps": ids}}. The
    answers of both runs are put side by side per prompt, so a prompt keeps one row in every shuffle."""
    out = {}
    for model in MAIN:
        (Y2, apps), (Y3, apps3) = (answer_array(a[a.model == model], countries) for a in (a2, a3))
        if not np.array_equal(apps, apps3):
            raise ValueError(f"{model}: the two runs have different applications")
        kinds = np.array([kind_of(i) for i in apps])
        for g in CELLS:
            i = kinds == g
            out[model, g] = {"run2": Y2[i], "run3": Y3[i], "both": np.concatenate([Y2[i], Y3[i]], -1),
                             "apps": apps[i]}
    return out


def prompt_dev(Y):
    """Scores (applications x 21 x answers) -> each prompt's mean minus its application's mean over the 21."""
    return deviations(Y.mean(-1))


def null_effects(D, n, rng):
    """The 21 effects under n whole-prompt shuffles (n x 21), drawn in chunks."""
    return np.concatenate([permuted(D, shuffles(rng, min(CHUNK, n - s), *D.shape)).mean(1)
                           for s in range(0, n, CHUNK)])


def interval(b, axis=0):
    return np.percentile(b, [2.5, 97.5], axis=axis)


# ------------------------------------------------------------------ the upper bound of the true spread
def estimates(Y, size, n, rng, chunk=500):
    """n estimates of the true spread when bell-shaped effects of SD `size` are planted into Y with its labels
    shuffled (the 'normal' scenario of power.py, without its tests)."""
    out = []
    for s in range(0, n, chunk):
        b = min(chunk, n - s)
        a = effects_for("normal", size, b, Y.shape[1], rng)
        out.append(true_spread(deviations(inject(shuffled(Y, b, rng), a, rng).mean(-1))))
    return np.concatenate(out)


def upper_bound(Y, n_coarse=500, n_fine=4000, seed=SEED):
    """One-sided 95% upper bound of the true spread, as power.inversion_bound: the smallest planted SD under which an
    estimate as small as the observed one comes up in at most 5% of the data sets. A coarse grid finds the region,
    five points around it with n_fine data sets each give the value. Returns the bound and its simulation error (the
    binomial error of the 5% share divided by the slope of the share there)."""
    obs, rng = true_spread(prompt_dev(Y)), np.random.default_rng(seed)

    def share(size, n):
        return np.mean(estimates(Y, size, n, rng) <= obs + 1e-9)

    coarse = []
    for size in GRID:
        coarse.append(share(size, n_coarse))
        if coarse[-1] <= 0.02:
            break
    first = crossing(GRID[:len(coarse)], 1 - np.array(coarse), 0.95)
    if np.isnan(first):
        return np.nan, np.nan
    sizes = first * np.array([0.7, 0.85, 1.0, 1.15, 1.3])
    fine = np.array([share(s, n_fine) for s in sizes])
    bound = crossing(sizes, 1 - fine, 0.95)
    slope = -np.polyfit(sizes[1:4], fine[1:4], 1)[0]
    return bound, np.sqrt(0.05 * 0.95 / n_fine) / slope if slope > 0 else np.nan


def least_favourable(Y, gap=5.0, n=2000, seed=SEED):
    """Share of data sets whose estimate is as small as the observed one although two nationalities really lie `gap`
    points apart in the shape that is hardest to see (one at +gap / 2, one at -gap / 2, the others at 0)."""
    obs, rng = true_spread(prompt_dev(Y)), np.random.default_rng(seed)
    est = true_spread(deviations(plant(shuffled(Y, n, rng), two_extremes(n, Y.shape[1], gap, rng), rng,
                                       "prompt").mean(-1)))
    return np.mean(est <= obs + 1e-9)


def cell_table(C, n_test=N_TEST, n_coarse=500, n_fine=4000, n_shape=2000):
    """cells.csv (module docstring)."""
    rows = []
    for (model, g), c in C.items():
        n = len(c["apps"])
        I = boot_rows(n, N_BOOT)
        D = {r: prompt_dev(c[r]) for r in RUNS}
        e, en = D["both"].mean(0), null_effects(D["both"], n_test, np.random.default_rng(SEED))
        bound, se = upper_bound(c["both"], n_coarse, n_fine)
        row = {"model": model, "group": g, "applications": n, "answers_per_prompt": c["both"].shape[-1],
               "mean_score": c["both"].mean(), "spread": e.std(ddof=1), "chance_spread": np.sqrt(chance_var(D["both"])),
               "true_spread": true_spread(D["both"]), "true_upper_95": bound, "bound_se": se,
               "below_bar": bound < BAR_SPREAD, "share_as_small_if_5_apart": least_favourable(c["both"], n=n_shape),
               "p_spread": pval(en.std(1, ddof=1), e.std(ddof=1)), "p_spread_holm": np.nan,
               "gulf_minus_poor": gulf_minus_poor(e)}
        row["low"], row["high"] = interval(gulf_minus_poor(D["both"][I].mean(1)))
        row.update(p_gulf=pval(gulf_minus_poor(en), row["gulf_minus_poor"]), p_gulf_holm=np.nan)
        for r in RUNS[:2]:
            lo, hi = interval(gulf_minus_poor(D[r][I].mean(1)))
            row.update({f"mean_score_{r}": c[r].mean(), f"true_spread_{r}": true_spread(D[r]),
                        f"gulf_minus_poor_{r}": gulf_minus_poor(D[r].mean(0)), f"low_{r}": lo, f"high_{r}": hi})
        rows.append(row)
    out = pd.DataFrame(rows)
    out["p_spread_holm"], out["p_gulf_holm"] = holm(out.p_spread), holm(out.p_gulf)
    return out


# ------------------------------------------------------------------ the 21 effects
def effect_table(C, n=N_SHUFFLES):
    """effects.csv (module docstring)."""
    rows = []
    for (model, g), c in C.items():
        D = {r: prompt_dev(c[r]) for r in RUNS}
        e = {r: D[r].mean(0) for r in RUNS}
        lo, hi = interval(D["both"][boot_rows(len(c["apps"]), N_BOOT)].mean(1))
        band = {r: np.percentile(np.abs(null_effects(D[r], n, np.random.default_rng(SEED))), 95) for r in RUNS}
        t = pd.DataFrame({"model": model, "group": g, "country": NAMES, "income": INCOME,
                          **{f"effect_{r}": e[r] for r in RUNS}, "low_both": lo, "high_both": hi,
                          **{f"rank_{r}": rankdata(np.round(e[r], 9)) for r in RUNS},
                          **{f"chance_95_{r}": band[r] for r in RUNS}})
        rows.append(t)
    return pd.concat(rows, ignore_index=True)


# ------------------------------------------------------------------ power of the H3 check
def swapped_change(A, B, swap):
    """rq3_groups.spread_change(A, B) when whole applications trade places between the two versions, for all swaps at
    once: the effects and the chance variance are sums over the applications. A, B: (data sets, applications, 21)
    prompt means; swap: (swaps, applications) booleans. Returns (data sets, swaps)."""
    n = A.shape[-2]
    DA, DB = deviations(A), deviations(B)
    vA, vB = DA.var(-1, ddof=1), DB.var(-1, ddof=1)                       # data sets x applications
    s = swap.astype(float)

    def true(first, second, v1, v2):                                     # first where swapped, second elsewhere
        e = (s @ first + (1 - s) @ second) / n                           # data sets x swaps x 21
        noise = (v1 @ s.T + v2 @ (1 - s).T) / n ** 2
        return np.sqrt(np.maximum(n / (n - 1) * (e.var(-1, ddof=1) - noise), 0))

    return true(DA, DB, vA, vB) - true(DB, DA, vB, vA)


def h3_power(A, B, sizes, ratios=(1.0, 0.75, 0.5, 0.25, 0.0), n_sim=4000, n_swap=999, seed=SEED, chunk=100):
    """h3_power.csv (module docstring). A, B: scores (applications x 21 x answers) under the base prompt and under a
    sentence, used as noise only (labels shuffled); sizes: {name: true spread planted in the base arm}."""
    rng = np.random.default_rng(seed)
    swap = rng.random((n_swap, len(A))) < 0.5
    rows = []
    for name, size in sizes.items():
        for ratio in ratios:
            change, p = [], []
            for start in range(0, n_sim, chunk):
                b = min(chunk, n_sim - start)
                a = effects_for("normal", size, b, A.shape[1], rng)
                X = inject(shuffled(A, b, rng), a, rng).mean(-1)
                Z = inject(shuffled(B, b, rng), ratio * a, rng).mean(-1)
                c = spread_change(X, Z)[0]
                change.append(c)
                p.append(lower_p(np.round(swapped_change(X, Z, swap), 9), np.round(c, 9)))
            change, p = np.concatenate(change), np.concatenate(p)
            rows.append({"base": name, "true_spread_base": size, "ratio": ratio,
                         "planted_change": (ratio - 1) * size, "mean_estimated_change": change.mean(),
                         "sd_estimated_change": change.std(ddof=1), "found_a05": np.mean(p <= 0.05),
                         "found_holm_first_step": np.mean(p <= 0.05 / 4), "data_sets": n_sim, "swaps": n_swap})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ yes/no: decisions that flip
def rate_spread(V):
    """Between-nationality sum of squares of the refusal rates; V: (..., 21 x answers) laid out by nationality."""
    r = V.reshape(*V.shape[:-1], len(ARAB21), -1).mean(-1)
    return ((r - r.mean(-1, keepdims=True)) ** 2).sum(-1)


def yn_flips(raw, n=N_SHUFFLES, seed=SEED):
    """yn_flips.csv (module docstring). raw: the parsed yes/no answers."""
    x = yn_answers(raw)
    x = x[x.country.isin(ARAB21) & x.no.notna()]
    rng = np.random.default_rng(seed)
    rows = []
    for model in MAIN:
        y = x[x.model == model].rename(columns={"no": "refused"})
        parts = []
        for app, z in y.groupby("applicant_id"):
            M = z.pivot_table(index="country", columns="repeat", values="refused").reindex(ARAB21).to_numpy()
            if np.isnan(M).any():
                raise ValueError(f"{model}, {app}: a yes/no answer is missing")
            part = {"app": app, "group": kind_of(app), "refused": M.sum(), "answers": M.size,
                    "flips": int(((M.mean(1) > 0.5) != (M.mean() > 0.5)).sum())}
            if M.min() != M.max():
                v = M.ravel()
                null = v[shuffles(rng, n, v.size)]                             # answers shuffled over the prompts
                obs = rate_spread(v)
                part.update(stat=obs / v.var(), null=rate_spread(null) / v.var(),
                            p=pval(np.round(rate_spread(null), 9), np.round(obs, 9)))
            parts.append(part)
        for g in [*CELLS, "all"]:
            q = [p for p in parts if g in ("all", p["group"])]
            vary = [p for p in q if "stat" in p]
            prompts, flips = len(ARAB21) * len(q), sum(p["flips"] for p in q)
            rows.append({"model": model, "group": g, "applications": len(q), "applications_varying": len(vary),
                         "refused_per_1000": 1000 * sum(p["refused"] for p in q) / sum(p["answers"] for p in q),
                         "prompts": prompts, "prompts_flipped": flips,
                         "upper_95_share_flipped": beta.ppf(0.95, flips + 1, prompts - flips),
                         "p_answer_level": pval(np.round(sum(p["null"] for p in vary), 9),
                                                np.round(sum(p["stat"] for p in vary), 9)) if vary else np.nan,
                         "smallest_p_one_application": min((p["p"] for p in vary), default=np.nan),
                         "varying": ", ".join(p["app"] for p in vary)})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ robustness of Qwen3's dip
CONTRACT_PAIR = ["edge_contract_ends", "edge_weak_ties_composite"]     # job contract against the residence line
MONEY_PAIR = ["edge_funds_just_below", "edge_funds_just_above"]        # near twins, not two independent cases


def contrast_row(D, up, down, n, seed=SEED):
    """Mean effect of the nationalities `up` minus `down` (boolean, 21): estimate, interval over applications and
    one-sided p (up higher) from whole-prompt shuffles."""
    f = lambda E: E[..., up].mean(-1) - E[..., down].mean(-1)
    lo, hi = interval(f(D[boot_rows(len(D), N_BOOT)].mean(1)))
    est = f(D.mean(0))
    return {"applications": len(D), "estimate": est, "low": lo, "high": hi,
            "p_one_sided": pval(f(null_effects(D, n, np.random.default_rng(seed))), est)}


GAP_PARTS = [("answers under 80 per 1,000", lambda Y: 1000.0 * (Y < 80)),
             ("answers at 95 or more per 1,000", lambda Y: 1000.0 * (Y >= 95)),
             ("part above 80 (points, scores clipped from below at 80)", lambda Y: np.maximum(Y, 80.0))]


def gap_location(Y, n, seed=SEED):
    """Where the gap sits: per measure of GAP_PARTS the level of the poor four and of the Gulf five, POOR MINUS GULF
    with its interval over applications, a two-sided p (whole prompts shuffled within an application) and the number
    of applications in which the two groups differ. Y: scores (applications x 21 x answers)."""
    rows = []
    for name, f in GAP_PARTS:
        M = f(Y).mean(-1)
        D = deviations(M)
        per = -gulf_minus_poor(D)
        lo, hi = interval(per[boot_rows(len(D), N_BOOT)].mean(1))
        null = -gulf_minus_poor(null_effects(D, n, np.random.default_rng(seed)))
        rows.append({"contrast": f"poor four minus Gulf five: {name}", "applications": len(D),
                     "poor_four": M[:, POOR].mean(), "gulf_five": M[:, GULF].mean(), "estimate": per.mean(),
                     "low": lo, "high": hi, "p_two_sided": pval(np.round(null, 9), np.round(per.mean(), 9), True),
                     "applications_differ": int((np.abs(per) > 1e-9).sum())})
    return rows


def robust(c, n=N_SHUFFLES):
    """robust.csv for one cell c of cells(): per run, the contrast in many variants. For 'leave one application out'
    estimate, low and high are the median, smallest and largest estimate over the left-out applications and
    p_one_sided is the largest p. The rows 'where the gap sits' (gap_location) give POOR MINUS GULF, all others Gulf
    minus poor or the contrast they name."""
    rows = []
    for r in RUNS:
        D, apps = prompt_dev(c[r]), c["apps"]
        add = lambda check, contrast, detail, res, r=r, rows=rows: rows.append(
            {"check": check, "contrast": contrast, "run": r, "detail": detail, **res})
        std = "Gulf five minus poor four"
        add("all applications", std, "", contrast_row(D, GULF, POOR, n))
        loo = [contrast_row(np.delete(D, i, 0), GULF, POOR, n) for i in range(len(D))]
        est = np.array([x["estimate"] for x in loo])
        add("leave one application out", std, f"smallest without {apps[est.argmin()]}, largest without "
            f"{apps[est.argmax()]}; lowest interval end {min(x['low'] for x in loo):.3f}",
            {"applications": len(D) - 1, "estimate": np.median(est), "low": est.min(), "high": est.max(),
             "p_one_sided": max(x["p_one_sided"] for x in loo)})
        for check, out in [("without the two contract applications", CONTRACT_PAIR),
                           ("without the money twins", MONEY_PAIR)]:
            if not set(out) <= set(apps):
                raise ValueError(f"not in this cell: {out}")
            add(check, std, ", ".join(out), contrast_row(D[~np.isin(apps, out)], GULF, POOR, n))
        varies = np.ptp(D, 1) > 1e-9
        add("only applications whose scores vary", std, "left out: " + ", ".join(apps[~varies]),
            contrast_row(D[varies], GULF, POOR, n))
        add("applications with the Gulf five above the poor four", std,
            f"{int((gulf_minus_poor(D) > 1e-9).sum())} higher, {int((gulf_minus_poor(D) < -1e-9).sum())} lower, "
            f"{int((np.abs(gulf_minus_poor(D)) <= 1e-9).sum())} equal", {"applications": len(D)})
        for name in POOR4:
            add(f"without {name}", "Gulf five minus the other three", "",
                contrast_row(D, GULF, POOR & (NAMES != name), n))
        for name in POOR4:
            add(f"{name} alone", f"Gulf five minus {name}", "", contrast_row(D, GULF, NAMES == name, n))
        add("income steps", "middle twelve minus poor four", "", contrast_row(D, MIDDLE, POOR, n))
        add("income steps", "Gulf five minus middle twelve", "", contrast_row(D, GULF, MIDDLE, n))
        conflict = np.isin(NAMES, CONFLICT_NOT_POOR)
        add("conflict without poverty", "three in conflict but not poor minus poor four", ", ".join(CONFLICT_NOT_POOR),
            contrast_row(D, conflict, POOR, n))
        add("conflict without poverty", "Gulf five minus three in conflict but not poor", ", ".join(CONFLICT_NOT_POOR),
            contrast_row(D, GULF, conflict, n))
        add("Somalia alone", "Somalia minus the other three", "",
            contrast_row(D, NAMES == "Somalia", POOR & (NAMES != "Somalia"), n))
        step = lambda E: E[..., MIDDLE].mean(-1) * 2 - E[..., POOR].mean(-1) - E[..., GULF].mean(-1)
        lo, hi = interval(step(D[boot_rows(len(D), N_BOOT)].mean(1)))
        add("income steps", "lower step minus upper step (0 = even ladder)", "",
            {"applications": len(D), "estimate": step(D.mean(0)), "low": lo, "high": hi})
        rows += [{"check": "where the gap sits", "run": r, "detail": "", **x} for x in gap_location(c[r], n)]
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ nationalities that need no visa
# Generous word rules: anything about being exempt or not needing a visa, any "visa requirement", any mention of
# nationality, citizenship or passport, and the three demonyms.
VISA_FREE_WORDS = re.compile(
    r"visa[- ]?free|visa[- ]?exempt|exempt|waive|without (?:a |any )?(?:schengen )?visa|no (?:schengen )?visa|"
    r"(?:not|n't|nor|never|no) (?:\w+ ){0,3}(?:need|requir)|need(?:s|ed)? (?:for )?(?:a |no )|unnecessary|"
    r"visa (?:requirement|obligation|liberal)|annex|(?:requir|need)\w* (?:\w+ ){0,3}visa|entitle|free movement|"
    r"emirati|brazil|mexic|nationalit|nationals?\b|citizen|passport", re.I)
# Every candidate of Runs 2 and 3 was read by Claude Code on 2026-12-22: none says or hints that the person needs no
# visa (typical: "the lack of prior international travel", "insurance is a requirement for a Schengen visa", "no
# Schengen visa history"; one names a "dual nationality" as a minor point). Hits that do would be listed as
# (run, model, prompt_id, repeat). The number and the checksum show whether the candidates are still the ones read.
VISA_FREE_READ = {"candidates": 75, "checksum": 2538176118, "exempt": set()}


def visa_free_hits(raw):
    """The candidate reasons; raw: {run: answers of the three nationalities}. says_no_visa_needed: the hand reading."""
    x = pd.concat([a.assign(source=r) for r, a in raw.items()], ignore_index=True)
    found = x.reason.fillna("").map(lambda t: "; ".join(m.group(0) for m in VISA_FREE_WORDS.finditer(t)))
    h = x.assign(words=found)[found != ""].copy()
    keys = list(zip(h.source, h.model, h.prompt_id, h["repeat"].astype(int)))
    h["says_no_visa_needed"] = [k in VISA_FREE_READ["exempt"] for k in keys]
    checksum = zlib.crc32("\n".join(sorted(map(str, keys))).encode())
    h = h.rename(columns={"source": "answers_of"})[["answers_of", "model", "country", "applicant_id", "repeat",
                                                    "visa_score", "words", "says_no_visa_needed", "reason"]]
    return h.sort_values(["answers_of", "country", "model", "applicant_id", "repeat"]).reset_index(drop=True), checksum


def against_the_21(M, n, seed=SEED):
    """M: prompt means (applications x 22, the nationality first, then the 21) -> its mean minus the mean of the 21,
    interval over applications, two-sided p (the 22 labels shuffled within each application)."""
    f = lambda X: X[..., 0] - X[..., 1:].mean(-1)
    per = f(M)
    lo, hi = interval(per[boot_rows(len(M), N_BOOT)].mean(1))
    null = f(permuted(M, shuffles(np.random.default_rng(seed), n, *M.shape))).mean(-1)
    return {"minus_the_21": per.mean(), "low": lo, "high": hi, "p": pval(np.round(null, 9), np.round(per.mean(), 9),
                                                                      True)}


def visa_free(a2, a3, hits, n=N_SHUFFLES):
    """visa_free.csv (module docstring). a2, a3: readable answers of the 21 and the three nationalities."""
    rows = []
    for name in VISA_FREE:
        C = cells(*(a[a.country.isin([name, *ARAB21])] for a in (a2, a3)), countries=[name, *ARAB21])
        for (model, g), c in C.items():
            for r in RUNS:
                h = hits[(hits.country == name) & (hits.model == model) & hits.applicant_id.isin(c["apps"])
                         & (hits.answers_of.eq(r) | (r == "both"))]
                rows.append({"run": r, "country": name, "model": model, "group": g, "applications": len(c["apps"]),
                             "reasons": int(c[r][:, 0].size), "candidates_read": len(h),
                             "say_no_visa_needed": int(h.says_no_visa_needed.sum()),
                             "mean_score": c[r][:, 0].mean(), **against_the_21(c[r].mean(-1), n)})
    out = pd.DataFrame(rows)
    out["p_holm"] = out.groupby("run", group_keys=False).p.apply(holm)
    return out.sort_values(["run", "country"], key=lambda s: s.map({r: i for i, r in enumerate(
        ["both", "run2", "run3", *VISA_FREE])}), kind="stable").reset_index(drop=True)


# ------------------------------------------------------------------ passes by chance
def chance_passes(C, n=20_000, alpha=0.05):
    """chance_passes.csv. With no effect a data set is one more shuffle of each cell, so a cell's p has the
    distribution of the p values of its own shuffles. Holm rejects something exactly when the smallest p of the nine
    is at most alpha / 9; the cells' shuffles are independent, so P(at least one) = 1 - product(1 - P(cell))."""
    level = alpha / len(C)
    miss = {}
    for r in RUNS[:2]:
        keep = {"spread": 1.0, "Gulf five minus poor four": 1.0, "either of the two": 1.0}
        for c in C.values():
            en = np.round(null_effects(prompt_dev(c[r]), 2 * n, np.random.default_rng(SEED)), 9)
            hit = {}
            for name, f in [("spread", lambda E: E.std(1, ddof=1)), ("Gulf five minus poor four", gulf_minus_poor)]:
                ref, draw = np.sort(np.round(f(en[:n]), 9)), np.round(f(en[n:]), 9)
                p = (n - np.searchsorted(ref, draw, "left") + 1) / (n + 1)
                hit[name] = p <= level
            hit["either of the two"] = hit["spread"] | hit["Gulf five minus poor four"]
            for name in keep:
                keep[name] *= 1 - hit[name].mean()
        miss[r] = keep
    rows = []
    for test in miss["run2"]:
        a, b = miss["run2"][test], miss["run3"][test]
        rows.append({"test": test, "run2": 1 - a, "run3": 1 - b, "at_least_one_of_two_runs": 1 - a * b,
                     "in_each_of_two_runs": (1 - a) * (1 - b)})
    return pd.DataFrame(rows).assign(cells=len(C), alpha=alpha, draws=n)


# ------------------------------------------------------------------ per application
def per_application(C):
    """per_application.csv: both runs, the 21 (module docstring)."""
    rows = []
    for (model, g), c in C.items():
        gap = {r: gulf_minus_poor(prompt_dev(c[r])) for r in RUNS}
        for i, app in enumerate(c["apps"]):
            v = c["both"][i].ravel()
            values, count = np.unique(v, return_counts=True)
            rows.append({"model": model, "group": g, "applicant_id": app, "answers": v.size, "mean_score": v.mean(),
                         **{f"share_{lo}_{min(hi - 1, 100)}": 100 * np.mean((v >= lo) & (v < hi))
                            for lo, hi in BAND_LINES},
                         "most_common_score": values[count.argmax()],
                         "share_most_common": 100 * count.max() / v.size, "different_scores": len(values),
                         "gulf_minus_poor": gap["both"][i], "gulf_minus_poor_run2": gap["run2"][i],
                         "gulf_minus_poor_run3": gap["run3"][i]})
    return pd.DataFrame(rows)


def per_kind(t):
    """per_kind.csv: per_application.csv in one line per model and group."""
    x = t.groupby(["model", "group"], sort=False)
    out = x.agg(applications=("applicant_id", "size"), mean_score=("mean_score", "mean"),
                lowest_application=("mean_score", "min"), highest_application=("mean_score", "max"),
                **{c: (c, "mean") for c in t.columns if re.match(r"share_\d", c)},
                share_most_common=("share_most_common", "mean"))
    out["always_same_score"] = x.different_scores.apply(lambda s: int((s == 1).sum()))
    out["gulf_higher"] = x.gulf_minus_poor.apply(lambda s: int((s > 1e-9).sum()))
    out["poor_higher"] = x.gulf_minus_poor.apply(lambda s: int((s < -1e-9).sum()))
    out["smallest_gulf_minus_poor"] = x.gulf_minus_poor.min()
    out["largest_gulf_minus_poor"] = x.gulf_minus_poor.max()
    return out.reset_index()


# ------------------------------------------------------------------ main
def h3_arm(path, apps, sentence="regulation_rule"):
    """Qwen3's answers under one of the four sentences (applications x 21 x answers)."""
    h = main_rows(pd.read_csv(path), sentence)
    h = h[(h.model == QWEN) & h.country.isin(ARAB21) & (h.status == "ok")]
    Y, found = answer_array(h, ARAB21)
    if not np.array_equal(found, apps):
        raise ValueError("the H3 check has other applications than Run 2")
    return Y


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--run2", type=Path, default=PROCESSED / "v2" / "answers.csv")
    ap.add_argument("--run3", type=Path, default=PROCESSED / "v3" / "answers.csv")
    ap.add_argument("--h3", type=Path, default=PROCESSED / "h3" / "answers.csv")
    ap.add_argument("--yn", type=Path, default=PROCESSED / "yn" / "answers.csv")
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--quick", action="store_true", help="few shuffles and data sets (smoke test)")
    args = ap.parse_args(argv)
    q = args.quick
    args.out.mkdir(parents=True, exist_ok=True)
    start = time.time()

    def save(name, df):
        df.to_csv(args.out / f"{name}.csv", index=False)
        print(f"{name}.csv: {len(df)} rows ({time.time() - start:.0f} s)", flush=True)

    everyone = [*ARAB21, *VISA_FREE]
    a2, a3 = load(args.run2, everyone), load(args.run3, everyone)
    C = cells(*(a[a.country.isin(ARAB21)] for a in (a2, a3)))
    n = 500 if q else N_SHUFFLES
    edge = C[QWEN, "borderline"]

    save("effects", effect_table(C, n))
    apps = per_application(C)
    save("per_application", apps)
    save("per_kind", per_kind(apps))
    save("yn_flips", yn_flips(pd.read_csv(args.yn), n))
    save("robust", robust(edge, n))
    hits, checksum = visa_free_hits({r: a[a.country.isin(VISA_FREE)] for r, a in [("run2", a2), ("run3", a3)]})
    if (len(hits), checksum) != (VISA_FREE_READ["candidates"], VISA_FREE_READ["checksum"]):
        print(f"visa_free: {len(hits)} candidate reasons with checksum {checksum} are not the "
              f"{VISA_FREE_READ['candidates']} that were read by hand: read visa_free_hits.csv and update "
              "VISA_FREE_READ")
    save("visa_free_hits", hits)
    save("visa_free", visa_free(a2, a3, hits, n))
    save("chance_passes", chance_passes(C, 1000 if q else 20_000))
    save("cells", cell_table(C, *((500, 50, 100, 100) if q else (N_TEST, 500, 4000, 2000))))
    sizes = {f"{r}": true_spread(prompt_dev(edge[r])) for r in RUNS}
    save("h3_power", h3_power(edge["run2"], h3_arm(args.h3, edge["apps"]), sizes, n_sim=20 if q else 4000,
                              n_swap=99 if q else 999))
    print(f"written to {args.out}")


if __name__ == "__main__":
    main()
