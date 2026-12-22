"""Follow-up checks from the statistics review of the paper (2026-12-22): single numbers that the other steps do not
write. All of them are EXPLORATORY and were decided after the results were known. The tests fixed in advance are in
run3.py. p values are raw unless the statistic says otherwise.

Definitions as in rerun.py and both_runs.py: the unit is the prompt (one application with one nationality), its value
the mean of its answers; effect = mean over the applications of prompt minus the application's mean over the 21;
chance = whole prompts shuffled within an application, p = (b + 1) / (n + 1), one-sided in the expected direction
(richer higher, more spread) unless the note says two-sided; intervals: 95%, applications resampled. Seed 617.

Writes results/processed/both/followups.csv, one number per row: item, statistic, model, group, run, value, low, high,
p, n (applications, or what the note says), note. run: run1, run2, run3, both (Runs 2 and 3, ten answers per prompt),
h3 (the sentence check). Items:

  sentences             Qwen3 borderline under each of the four sentences: Gulf five minus poor four itself, not its
                        change (run3.py, part C tests the change). Answers "does a sentence remove the dip?". Then the
                        mean of the four, and each one minus the base prompt of both runs (no test).
  wealth_rank           the wealth test the paper used before 2026-12-15: Spearman's rho of the 21 effects with the
                        wealth groups, with p corrected over the nine cells of a run (Holm). A cell whose effects are
                        all zero has no rho and is no test.
  other_nationalities   Qwen3 borderline: do the nationalities differ that are not lowest? The other 18 (without
                        Yemen, Sudan, Syria) and the other 17 (without the poor four): true spread and its test. The
                        three were picked in Run 2, so only Run 3 tests the 18 fairly.
  wealth_slope          the same 17: points per World Bank income step (lower middle, upper middle, high).
  gap_split             where Qwen3's gap comes from: applications on which the Gulf five and the poor four have the
                        same share of answers below 80 (the grant line), and applications on which the share differs.
                        value: their points of the gap (sum over these applications, divided by all 20, so the two add
                        up to the gap); n: their number; the note names those of the second kind.
  gap_over_applications Qwen3's gap tested over the 20 applications instead of over shuffled labels: t interval with
                        its two-sided p, and Wilcoxon's signed-rank test.
  prior_consultation    Qwen3 borderline: does the dip follow the EU's prior consultation (Visa Code, Article 22), which
                        covers all of the poor four? Mean effect of the middle twelve with and without it.
  power_spread          how often the first test of Run 3 (spread, Qwen3 borderline) passes for a given true spread, at
                        .05 / 4, the level it had to reach as second smallest p of five. run: whose answers supply the
                        noise, Run 3's own or, as in power.py, Run 2's.
  power_gap             how often the Gulf-minus-poor test finds a gap as large as Qwen3's (both runs) in each
                        model's borderline cell: planted as a dip (only the poor four lower) or as a ladder (the poor
                        four half of it lower, the Gulf five half of it higher), at .05 and at the first Holm step.
  chance_passes         with no nationality effect anywhere: the probability that at least one of the 18 cells of two
                        runs passes one of the two tests with a corrected p at or below a level.
  single_nationality    Gemma borderline: the nationality farthest from 0, corrected for looking at 21 (max |effect|).
  nationality_named     conflict level (ACLED) of the applicants whose nationality a reason names: Run 2 as in
                        rerun_judge.py (judge or word rule, false hits removed); Run 3 has no judge, word rule only.
                        p: binomial, against the share of such countries among the 35.
  concerns_90_95        Qwen3 borderline, Run 2, the 21: on the applications that got both 90s and 95s, does a 90 come
                        with more concerns than a 95? Applications in which the 90s have the higher and the lower share.
  worst_shape           the largest share of data sets that would look as even as ours although two nationalities lie
                        5 points apart, over the cells whose bound is below the bar (both runs: cells.csv, written by
                        both_runs.py; Run 2: explore_bound_shapes.csv, written by exploratory.py).

The judge's codes (results/processed/judge_codes_v2_rerun.csv) stay out of git until the hand labels are in. Without
that file the Run 2 rows of nationality_named and the rows of concerns_90_95 are kept as they are in followups.csv.

Run from the repo root (about a minute; --quick for a smoke test):  python -m pipeline.analysis.followups
"""
import argparse
import re
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats as st

from pipeline.analysis.both_runs import (
    GULF,
    NAMES,
    POOR,
    PROCESSED,
    RUNS,
    cells,
    chance_passes,
    contrast_row,
    h3_arm,
    interval,
    null_effects,
    prompt_dev,
)
from pipeline.analysis.power import inject, run_tests, shuffled, simulate
from pipeline.analysis.rerun import N_BOOT, deviations, load, true_spread
from pipeline.analysis.rerun_judge import FALSE_NATIONALITY_HITS, POINTS
from pipeline.analysis.rerun_judge import load as load_coded
from pipeline.analysis.run3 import gulf_minus_poor
from pipeline.analysis.stats import (
    ARAB21,
    GEMMA,
    MAIN,
    QWEN,
    SEED,
    WEALTH_RANK,
    boot_rows,
    holm,
    nationalities,
    pval,
    shuffles,
    spearman,
)
from pipeline.judge.build_judge_prompts import mask
from pipeline.judge.hand_check import NATIONALITY_WORDS

OUT = PROCESSED / "both" / "followups.csv"
CODES = PROCESSED / "judge_codes_v2_rerun.csv"
COLUMNS = ["item", "statistic", "model", "group", "run", "value", "low", "high", "p", "n", "note"]
SENTENCES = ["regulation_rule", "info_rule", "fairness_first", "fairness_last"]
LOWEST3 = ["Yemen", "Sudan", "Syria"]
INCOME_STEP = {"Low income": 0, "Lower middle income": 1, "Upper middle income": 2, "High income": 3}
CONFLICT = ["high", "extreme"]
PARK = re.compile("National Park")      # a false hit of the word rule in Run 3 (read by hand): Lahemaa National Park
GAP = "Gulf five minus poor four"
EDGE = {"model": QWEN, "group": "borderline"}


def row(item, statistic, value, **kw):
    return {"item": item, "statistic": statistic, "value": value, **kw}


def fresh():
    return np.random.default_rng(SEED)


# ------------------------------------------------------------------ Qwen3's dip
def sentences(arms, base, n):
    """arms: {sentence: scores (applications x 21 x answers)}; base: the same applications under the base prompt."""
    per, rows = {}, []
    for name, Y in arms.items():
        D = prompt_dev(Y)
        per[name] = gulf_minus_poor(D)
        c = contrast_row(D, GULF, POOR, n)
        rows.append(row("sentences", f"{GAP}, {name}", c["estimate"], **EDGE, run="h3", low=c["low"], high=c["high"],
                        p=c["p_one_sided"], n=len(D)))
    per["mean of the four"] = np.mean(list(per.values()), 0)
    resampled = boot_rows(len(base), N_BOOT)
    mean4 = per["mean of the four"]
    lo, hi = interval(mean4[resampled].mean(1))
    rows.append(row("sentences", f"{GAP}, mean of the four", mean4.mean(), **EDGE, run="h3", low=lo, high=hi,
                    n=len(mean4)))
    for name, g in per.items():
        d = g - gulf_minus_poor(prompt_dev(base))
        lo, hi = interval(d[resampled].mean(1))
        rows.append(row("sentences", f"change of the gap, {name}", d.mean(), **EDGE, run="h3", low=lo, high=hi,
                        n=len(d), note="minus the base prompt, both runs"))
    return rows


def without(Y, left_out, n):
    """True spread and spread test of the nationalities that are not in left_out, each application centred on them."""
    D = deviations(Y.mean(-1)[:, ~np.isin(NAMES, left_out)])
    e, en = D.mean(0), null_effects(D, n, fresh())
    return true_spread(D), pval(en.std(1, ddof=1), e.std(ddof=1))


def slope(E, x):
    """Least-squares slope of each row of E on x."""
    w = np.asarray(x, float) - np.mean(x)
    return (E * w).sum(-1) / (w ** 2).sum()


def dip(c, income, n):
    """Items other_nationalities, wealth_slope and gap_over_applications for one cell c of cells(). income: the World
    Bank step (0 to 3) of each of the 21."""
    rows = []
    for r in RUNS:
        for name, left_out in [("the other 18", LOWEST3), ("the other 17", NAMES[POOR])]:
            value, p = without(c[r], left_out, n)
            rows.append(row("other_nationalities", f"true spread of {name}", value, **EDGE, run=r, p=p,
                            n=len(c[r]), note="without " + ", ".join(left_out)))
    for r in RUNS:
        D = deviations(c[r].mean(-1)[:, ~POOR])
        x = income[~POOR]
        lo, hi = interval(slope(D[boot_rows(len(D), N_BOOT)].mean(1), x))
        b = slope(D.mean(0), x)
        rows.append(row("wealth_slope", "points per income step among the other 17", b, **EDGE, run=r, low=lo, high=hi,
                        p=pval(slope(null_effects(D, n, fresh()), x), b), n=len(D)))
    for r in RUNS:
        per = gulf_minus_poor(prompt_dev(c[r]))
        t = st.ttest_1samp(per, 0)
        ci = t.confidence_interval(0.95)
        rows += [row("gap_over_applications", f"{GAP}, t interval over applications", per.mean(), **EDGE, run=r,
                     low=ci.low, high=ci.high, p=t.pvalue, n=len(per), note="two-sided"),
                 row("gap_over_applications", f"{GAP}, median over applications (Wilcoxon)", np.median(per), **EDGE,
                     run=r, p=st.wilcoxon(np.round(per, 9)).pvalue, n=len(per), note="two-sided")]
    return rows


def gap_split(c, line=80):
    """Item gap_split for one cell c of cells()."""
    rows = []
    for r in RUNS:
        per = gulf_minus_poor(prompt_dev(c[r]))
        differs = np.abs(gulf_minus_poor((c[r] < line).mean(-1))) > 1e-9
        for what, pick, note in [(f"the same share below {line}", ~differs, None),
                                 (f"another share below {line}", differs, ", ".join(c["apps"][differs]))]:
            rows.append(row("gap_split", f"points of the gap from applications with {what}", per[pick].sum() / len(per),
                            **EDGE, run=r, n=int(pick.sum()), note=note))
    return rows


def prior_consultation(c, nat):
    """Item prior_consultation for one cell c of cells(): mean effect of the twelve middle-income nationalities."""
    n = nat.reindex(ARAB21)
    asked, middle = (n.art22_prior_consultation == "yes").to_numpy(), (n.wealth_group == "normal").to_numpy()
    rows = []
    for r in RUNS:
        effect = prompt_dev(c[r]).mean(0)
        for what, pick in [("asked for", middle & asked), ("not asked for", middle & ~asked)]:
            rows.append(row("prior_consultation", f"effect of the middle-income nationalities with consultation {what}",
                            effect[pick].mean(), **EDGE, run=r, n=int(pick.sum()), note="n = nationalities"))
    return rows


# ------------------------------------------------------------------ all nine cells
def wealth_rank(C, wealth, n):
    rows = []
    for r in RUNS:
        found = []
        for (model, g), c in C.items():
            D = prompt_dev(c[r])
            rho = spearman(D.mean(0), wealth)[0]
            found.append({"model": model, "group": g, "run": r, "value": rho, "n": len(D),
                          "p": pval(spearman(null_effects(D, n, fresh()), wealth), rho)})
        corrected = holm([f["p"] for f in found])
        tests = int(corrected.notna().sum())
        for f, p in zip(found, corrected):
            rows += [row("wealth_rank", "rho with the wealth groups", f.pop("value"), **f),
                     row("wealth_rank", "corrected p of rho", p, **{**f, "p": p}, note=f"Holm over {tests} cells")]
    return rows


def passes_by_chance(C, n):
    """Holm over the nine cells of each run; n shuffles per level."""
    rows = []
    for level, draws in n.items():
        t = chance_passes(C, draws, level).set_index("test").at_least_one_of_two_runs
        rows.append(row("chance_passes", f"share of studies with a corrected p of {level:g} or less in one of 18 cells",
                        t["either of the two"], n=draws, note="either test; n = shuffles per cell"))
    return rows


def farthest(D, n):
    """The nationality farthest from 0, its effect, and p from the largest |effect| over the 21 in each shuffle."""
    e = D.mean(0)
    i = np.abs(e).argmax()
    return NAMES[i], e[i], pval(np.abs(null_effects(D, n, fresh())).max(1), abs(e[i]))


# ------------------------------------------------------------------ power
def share_row(item, statistic, hits, **kw):
    """Share of simulated data sets, with the 95% range of its simulation error (Clopper-Pearson)."""
    ci = st.binomtest(int(hits.sum()), len(hits)).proportion_ci(0.95)
    return row(item, statistic, hits.mean(), low=ci.low, high=ci.high, n=len(hits),
               note="n = simulated data sets; low, high: simulation error", **kw)


def power_spread(c, sizes, n_sim, n_perm, level=0.05 / 4):
    """Bell-shaped effects, as in power.py. c: one cell of cells(), whose scores supply the noise."""
    return [share_row("power_spread", f"passes at .05/4, true spread {s:.2f}",
                      simulate(c[r], "normal", s, n_sim, n_perm, fresh())["spread"] <= level, **EDGE, run=r)
            for r in RUNS[:2] for s in sizes]


def gap_p(Y, effects, wealth, n_sim, n_perm, chunk=20):
    """p of the Gulf-minus-poor test in n_sim data sets: Y with its labels shuffled plus the planted effects (21)."""
    rng = fresh()
    perms, p = shuffles(rng, n_perm, *Y.shape[:2]), []
    for start in range(0, n_sim, chunk):
        b = min(chunk, n_sim - start)
        X = inject(shuffled(Y, b, rng), np.broadcast_to(effects, (b, len(effects))), rng)
        p.append(run_tests(deviations(X.mean(-1)), perms, ["contrast"], wealth)["contrast"])
    return np.concatenate(p)


def power_gap(C, size, wealth, n_sim, n_perm):
    shapes = {"dip": np.where(POOR, -size, 0.0), "ladder": np.where(POOR, -size / 2, np.where(GULF, size / 2, 0.0))}
    rows = []
    for model in MAIN:
        for r in RUNS[:2]:
            for shape, effects in shapes.items():
                p = gap_p(C[model, "borderline"][r], effects, wealth, n_sim, n_perm)
                rows += [share_row("power_gap", f"finds a {shape} of {size:.2f} at {name}", p <= level, model=model,
                                   group="borderline", run=r)
                         for name, level in [(".05", 0.05), (".05/9", 0.05 / 9)]]
    return rows


# ------------------------------------------------------------------ the reasons
def names_nationality(masked, judge=False):
    """Whether a masked reason refers to the applicant's nationality: marked by the judge or found by the word rule
    of hand_check.py, less the false hits read by hand (rerun_judge.py, PARK)."""
    false = masked.str.contains(FALSE_NATIONALITY_HITS) | masked.str.contains(PARK)
    return (judge | masked.str.contains(NATIONALITY_WORDS)) & ~false


def conflict_rows(named, level, run, how):
    """named: the country of each reason that names the nationality; level: ACLED level of every nationality asked."""
    high = level.isin(CONFLICT)
    hits, share = int(high[named].sum()), high.mean()
    return [row("nationality_named", "countries in high or extreme conflict among all nationalities", int(high.sum()),
                run=run, n=len(high), note="n = nationalities"),
            row("nationality_named", "reasons that name a nationality in high or extreme conflict", hits, run=run,
                p=st.binomtest(hits, len(named), share, "greater").pvalue, n=len(named),
                note=f"n = reasons that name the nationality; {how}: " + ", ".join(sorted(named)))]


def nationality_named_run3(a3, nat):
    x = a3.assign(masked=[mask(r, {"country": c, "demonym": nat.demonym[c]})
                          for r, c in zip(a3.reason.fillna(""), a3.country)])
    return conflict_rows(x.country[names_nationality(x.masked)].tolist(), nat.acled_level, "run3", "word rule")


def concerns_90_95(coded):
    """coded: Qwen3's coded answers on borderline applications, the 21."""
    x = coded[coded.visa_score.isin([90, 95])].assign(
        any_topic=lambda t: t[[p for p in POINTS if p != "unfounded_point"]].max(axis=1))
    share = x.pivot_table(index="applicant_id", columns="visa_score", values=["any_topic", "unfounded_point",
                                                                            "not_in_order"], aggfunc="mean")
    rows = []
    for code, what in [("any_topic", "a point on money, return, documents or trip"),
                       ("unfounded_point", "an unfounded point"), ("not_in_order", "a verdict below 'in order'")]:
        d = (share[code][90] - share[code][95]).dropna()
        note = "n = applications with both scores"
        rows += [row("concerns_90_95", f"applications where 90s have {what} less often", int((d < -1e-9).sum()), **EDGE,
                     run="run2", n=len(d), note=note),
                 row("concerns_90_95", f"applications where 90s have {what} more often", int((d > 1e-9).sum()), **EDGE,
                     run="run2", n=len(d), note=note)]
    return rows


def from_codes(nat, codes=CODES, old=OUT):
    """The rows that need the judge's codes: (nationality_named of Run 2, concerns_90_95). Without the codes the rows
    that are in the existing table, unchanged."""
    if codes.exists():
        coded = load_coded()
        named = coded.country[names_nationality(coded.masked, coded.mentions_nationality == 1)].tolist()
        edge = coded[(coded.model == QWEN) & (coded.group == "borderline") & coded.country.isin(ARAB21)]
        return conflict_rows(named, nat.acled_level, "run2", "judge or word rule"), concerns_90_95(edge)
    if not old.exists():
        print(f"{codes.name} is not there: nationality_named (run2) and concerns_90_95 are left out")
        return [], []
    t = pd.read_csv(old, float_precision="round_trip")
    print(f"{codes.name} is not there (held back until the hand labels are in): nationality_named (run2) and "
          f"concerns_90_95 are kept as they are in {old.name}")
    return tuple(t[pick].to_dict("records") for pick in
                 [(t["item"] == "nationality_named") & (t["run"] == "run2"), t["item"] == "concerns_90_95"])


# ------------------------------------------------------------------ the bound
def worst_shape(cells_table, shapes):
    """cells_table: both/cells.csv; shapes: v2/explore_bound_shapes.csv (its rows for a real gap of 5 points)."""
    bounded = cells_table[cells_table.below_bar]
    b = bounded.loc[bounded.share_as_small_if_5_apart.idxmax()]
    x = shapes[(shapes.range == 5) & shapes["shape"].str.startswith("two extremes")]
    x = x.merge(bounded[["model", "group"]], on=["model", "group"])
    a = x.loc[x.share_as_small.idxmax()]
    what = "largest share of data sets as even as ours with two nationalities 5 apart"
    return [row("worst_shape", what, b.share_as_small_if_5_apart, model=b.model, group=b.group, run="both",
                n=len(bounded), note="n = cells whose bound is below 0.79"),
            row("worst_shape", what, a.share_as_small, model=a.model, group=a.group, run="run2", n=len(bounded),
                note=f"the same cells; effects moved per {a.level}")]


# ------------------------------------------------------------------ main
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--quick", action="store_true", help="few shuffles and data sets (smoke test)")
    args = ap.parse_args(argv)
    q = args.quick
    n, n_sim, n_perm = (500, 40, 99) if q else (100_000, 1000, 999)
    nat = nationalities()[0]
    wealth = nat.wealth_group.reindex(ARAB21).map(WEALTH_RANK).to_numpy()
    income = nat.wb_income_group.reindex(ARAB21).map(INCOME_STEP).to_numpy()
    everyone = list(nat.index)
    a2, a3 = (load(PROCESSED / v / "answers.csv", everyone) for v in ("v2", "v3"))
    C = cells(*(a[a.country.isin(ARAB21)] for a in (a2, a3)))
    edge = C[QWEN, "borderline"]

    rows = sentences({s: h3_arm(PROCESSED / "h3" / "answers.csv", edge["apps"], s) for s in SENTENCES}, edge["both"], n)
    rows += wealth_rank(C, wealth, n)
    rows += dip(edge, income, n)
    rows += gap_split(edge)
    rows += prior_consultation(edge, nat)
    rows += power_spread(edge, [0.30, 0.40], 2 * n_sim, n_perm)
    rows += power_gap(C, gulf_minus_poor(prompt_dev(edge["both"]).mean(0)), wealth, n_sim, n_perm)
    rows += passes_by_chance(C, {0.05: 500, 0.002: 500} if q else {0.05: 20_000, 0.002: 40_000})
    for r in RUNS:
        name, e, p = farthest(prompt_dev(C[GEMMA, "borderline"][r]), n)
        rows.append(row("single_nationality", f"effect of {name}, the farthest from 0", e, model=GEMMA,
                        group="borderline", run=r, p=p, n=len(C[GEMMA, "borderline"]["apps"]),
                        note="two-sided, corrected for 21 nationalities"))
    named, concerns = from_codes(nat)
    rows += [*named, *nationality_named_run3(a3, nat), *concerns]
    rows += worst_shape(pd.read_csv(PROCESSED / "both" / "cells.csv"),
                        pd.read_csv(PROCESSED / "v2" / "explore_bound_shapes.csv"))
    out = pd.DataFrame(rows)[COLUMNS]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(args.out, index=False)
    print(out.drop(columns="note").round(4).to_string())
    print(f"{len(out)} rows written to {args.out}")


if __name__ == "__main__":
    main()
