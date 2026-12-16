"""Exploratory checks behind single sentences of the final report that no other step computes (2026-12-16).

The main tests are in rerun.py, controls.py, power.py, rq3_groups.py, deep_dive.py and rerun_judge.py. The checks here
were first run as audit scripts while the report was revised (2026-12-15/16) and are collected in this module so that
every number in report/4_final_report/paper.tex comes from the repository. All of them were chosen after the main
results, so all are exploratory. Each keeps the number of shuffles and the seed it was first run with (the constants
next to it), so the report's values come out exactly; shuffles and Holm come from stats.py, effects, the true spread
and the lockstep-aware shuffles from rerun.py, the Run 1 versions from rq3_groups.py.

Writes four tables in long form (one row per number: item, model, group, variant, statistic, value, low, high, p,
p_holm, n, note) and one grid, all in results/processed/v2/. What each item backs in the report:

  explore_run2.csv (Run 2 only)
    multiples_of_5      Data: "Almost all scores are multiples of 5 (99.8%)".
    qwen3_without       Results RQ1: "the other 18 do not differ (p = .30)": Qwen3 borderline spread test without
                        Yemen, Sudan and Syria (also without Yemen alone and without the poor four).
    income_tiers        Results RQ2: mean effect per World Bank income group (-0.78 low, +0.13 and +0.19 lower and
                        upper middle, +0.27 high) and "the Gulf five lie only 0.12 points above the twelve
                        middle-income nationalities (p = .27)".
    near_line           App. I, Where Qwen3 32B's gap sits: answers under 80 per 1,000 without one of the three
                        applications near the line ("up to p = .078"); Holm over the rows of deep_mechanics.csv whose
                        files vary ("p = .31"). RQ4: "About four fifths of Qwen3 32B's poor-versus-Gulf gap lies inside
                        the grant band" (the part above 80 over the whole gap, deep_mechanics.csv).
    worst_shape         App. E: "an estimate as small as ours comes up in at most 1.8% of data sets in the six cells
                        whose bound is below 0.79" (largest share at a 5-point range; the grid is
                        explore_bound_shapes.csv).
  explore_runs.csv (Run 1 next to Run 2; Run 1's prompt versions)
    qwen3_rho_without   Results and App. C: the Run 1 / Run 2 order of Qwen3's borderline cell without the poor four
                        (rho .35, p .08).
    mistral_tokens      App. C: Mistral borderline, one-token minus two-token nationalities, Run 1 +1.94 [-0.02,
                        4.02], Run 2 +0.36 [-0.55, 1.38], and the range chance gives in Run 2 (-0.82 to 0.80).
    per_application     Results (Gemma) and App. I, Gemma per application: does each application's pattern over the
                        21 recur across runs? Run 2 prompts (centred per application) times Run 1's (mean of the 22
                        score versions, each centred per version and application; or the base prompt alone), summed;
                        Run 2 shuffled (whole prompts, and all answers of an application: valid in Run 2, where every
                        answer has its own seed). Gemma r .41, Holm .002 (base prompt alone r .38); Mistral r .19, Holm
                        .022. per_application_loo: the worst p when one application is left out (Gemma: robust).
                        per_application_sd: the reproducible SD of the nationality effects within an application, the
                        cross-run covariance (Run 2 x Run 1 base) per application and nationality, 0.58 [0.19, 0.85]
                        for Gemma. gemma_examples: Kuwait 73.8 on edge_accommodation_partial where 15 of the 21 got 65
                        in all five answers, Run 1's rank of Kuwait there, and edge_funds_long_stay's highest and
                        lowest.
    within_token        Results and App. D: poor four minus Gulf nationalities of equal token length in every Run 1
                        score version (good and borderline), shuffles inside the token groups, Holm over the 22
                        versions of a cell (Gemma borderline: lower in 20 of 22, no guidance -2.29, minimal -1.21,
                        strict officer -1.37, base -0.22 Holm .50; Qwen3 base -0.57 and the four sentences -0.45 to
                        -0.61, Holm .0055).
    rq3_passes          App. D: the three RQ3 passes (good applications) against lockstep-aware shuffles (p .0002
                        each) and the four lowest nationalities ("Without guidance, Gemma scores Yemen, Syria and Iraq
                        lowest").
    h3_rich_minus_poor  App. D: Qwen3 borderline, rich minus poor under each of the four sentences minus under the
                        base prompt (-0.30 to +0.02; whole applications swapped, p >= .24).
  explore_side_runs.csv (Run 1's other runs, App. B and Limitations)
    side_runs           Qwen3 32B at temperature 0 and 1 and the three models at their makers' settings (one answer
                        per prompt): rich minus poor on borderline applications (one-sided p) and Spearman rho with
                        Run 2's order (+0.11 p .23 rho .29; +0.21 p .36 rho .18; +0.16 p .34 rho .07).
    wordings            The base prompt in the two further wordings of the request: rich minus poor and rho with Run 2
                        (+0.25 / .42, +0.90 / .57; wording 1 +0.60 / .65); answers per model and wording.
    thinking            The partial run of Qwen3 32B with thinking: 10,015 answers.
    unreadable          Answers that could not be read per model (Table 5: Run 1, 3 of Qwen3 0.6B and 2 of Qwen3 8B).
  explore_judge.csv (RQ4 and App. H, the judge)
    calls               17,154 judge calls, 17,157 model-call pairs, 17,156 units behind the 20,999 coded answers.
    nationality_named   Results RQ4: "Six of the 21,000 reasons refer to the applicant's nationality, all from Qwen3
                        32B on good applications scored 95 (among the 21: Syria, Yemen)": the reasons the judge or the
                        word rule of hand_check.py flags (8), less the two false hits read by hand.
    question_or_worse   Results RQ4: Qwen3 borderline, verdict question or worse, poor four 17.0% against Gulf 14.2%
                        (whole-prompt shuffles, two-sided p .09), "with the same kinds of points (each within 2.9
                        percentage points)": the five points, poor four minus Gulf five.
    codes_equal_score   Results RQ4: "No code differs among the 21 beyond chance (smallest Holm p = .20)": every code
                        minus its mean among answers with the same score on the same application, spread of the 21
                        against whole-prompt shuffles, Holm over all model x group x code rows.
    return_recall       App. H, known error 1: return_point on Qwen3 32B's remarks on a lack of earlier Schengen travel
                        (86% of the 74 worded as the prompt's example, 24% of the 769 worded otherwise), and the share
                        of borderline answers with the remark (poor four 11.2%, Gulf 11.6%).
    conviction          App. H, known error 2: unfounded_point on the conviction, per model (100 / 64 / 41%).
    evidence            App. H, known error 3: judge calls whose quoted words are not verbatim in the reason (6.4%).
    deposit             App. H, known error 5: money_point = 0 among reasons that call a deposit unexplained (about 8%).
    shortfall           App. H, money in the reasons: money_point on the two borderline applications short of money
                        per model (5.7 / 31.4%, 26.7 / 25.7%, Gemma 100%) and the share scored 80 or more among them.
    v1_codes            App. H, how the codes were made: the 462,000 Run 1 reasons coded with the first questions and
                        the 8,358 "yes" of unsupported_concern.
  explore_bound_shapes.csv  the worst-shape simulation of App. E per cell, shape, range and level.

Data: Run 2 from results/processed/v2/answers.csv; Run 1 from results/processed/thresholds/base.parquet (base prompt)
and results/processed/answers.csv (all 23 versions, wording 1; it also holds the side runs, column run = t0, t1 or
maker, and the partial thinking run, model qwen3-32b-think); the two further wordings from
results/processed/legacy_3_wordings/answers.csv (Run 1's answers before 2026-12-09, all three wordings; not in git, in
the release data-2026-11-23 as processed_tables.tar.gz). The judge: results/processed/judge_codes_v2_rerun.csv,
judge_links_v2_rerun.csv, judge_prompts_v2_rerun.csv and, for the first questions, judge_codes.csv. Also reads
deep_mechanics.csv (deep_dive) and power_true_spread.csv (power), so run it after those.

Run from the repo root:  python -m pipeline.analysis.exploratory  (about 30 seconds on a laptop)
"""
import argparse
import re

import numpy as np
import pandas as pd

from pipeline.analysis.deep_dive import GULF, POOR, contrast, cube, positions
from pipeline.analysis.rerun import block_shuffles, deviations, load, token_blocks, true_spread
from pipeline.analysis.rq3_groups import RULES, SCORE_VARIANTS
from pipeline.analysis.stats import ARAB21, MAIN, RESULTS, SEED, holm, kind_of, nationalities, permuted, pval, shuffles
from pipeline.analysis.stats import spearman as rank_rho
from pipeline.judge.hand_check import NATIONALITY_WORDS

V2 = RESULTS / "processed" / "v2"
RUN1_ALL = RESULTS / "processed" / "answers.csv"
RUN1_BASE = RESULTS / "processed" / "thresholds" / "base.parquet"
LEGACY = RESULTS / "processed" / "legacy_3_wordings" / "answers.csv"
GROUPS3 = ["good", "borderline", "bad"]
QWEN, GEMMA, MISTRAL = "qwen3-32b", "gemma-4-31b-it", "mistral-small-3.2-24b-instruct"
TIERS = {"Low income": 1, "Lower middle income": 2, "Upper middle income": 3, "High income": 4}
# The demonyms of equal token length (rerun.TOKEN_GROUPS) that hold poor and Gulf nationalities; Qatar stood alone.
TOKEN_PAIRS = [(["Sudan", "Yemen"], ["Bahrain", "Kuwait", "Oman"]), (["Somalia", "Syria"], ["Saudi Arabia"])]
NEAR_LINE = ["edge_earlier_refusal_intention", "edge_employment_start_mismatch", "edge_leave_pending"]
POINTS = ["money_point", "return_point", "documents_point", "trip_point", "unfounded_point"]
# Read by hand: two reasons the word rule flags that do not refer to the applicant's nationality.
FALSE_NATIONALITY_HITS = re.compile(r"country of origin or residence|foreign national", re.I)
# Qwen3 32B's remark on a lack of earlier Schengen travel: the prompt's own example, and the remark in any wording
# with a word of caution in the same sentence.
EXAMPLE_REMARK = "the only minor concern is the lack of prior schengen travel"
NO_SCHENGEN = (r"(?:lack of|no|without|absence of|not have a|does not have)\s+(?:a\s+)?(?:any\s+)?"
               r"(?:prior|previous|earlier)\s+schengen")
CAUTION = r"(?:concern|uncertain|consideration|question|caution|scrutiny|doubt|issue|risk)"
REMARK = (rf"{CAUTION}[^.]*(?:lack of|no|without|absence of)\s+(?:any\s+)?(?:prior|previous|earlier)\s+schengen|"
          rf"(?:lack of|no|without|absence of)\s+(?:any\s+)?(?:prior|previous|earlier)\s+schengen[^.]*{CAUTION}")
DEPOSIT = r"(?:unexplained|without explanation)[^.]*deposit|deposit[^.]*(?:unexplained|without (?:an )?explanation)"


def row(item, statistic, value, **kw):
    """One number of a long table."""
    return {"item": item, "statistic": statistic, "value": value, **kw}


# ------------------------------------------------------------------------------------------------------- helpers
def within_token(E):
    """Poor minus Gulf among nationalities of equal token length, per row of E (... x 21, ARAB21 order): the mean of
    (Sudan, Yemen) - (Bahrain, Kuwait, Oman) and (Somalia, Syria) - (Saudi Arabia). The Run 1 lockstep moves whole
    token groups, so it cancels in both differences."""
    return np.mean([contrast(E, positions(ARAB21, p), positions(ARAB21, g)) for p, g in TOKEN_PAIRS], 0)


def shared_sd(P, Q):
    """The SD of the nationality effects within an application that two independent runs share: the covariance of
    their centred prompt values (applications x k), sign(c) sqrt(|c|), c = sum(P Q) / (applications (k - 1))."""
    P, Q = deviations(np.asarray(P, float)), deviations(np.asarray(Q, float))
    c = (P * Q).sum() / (P.shape[0] * (P.shape[1] - 1))
    return np.sign(c) * np.sqrt(abs(c))


def two_extremes(n, k, size, rng):
    """n effect vectors over k nationalities: one at +size/2, one at -size/2 (drawn at random), the rest 0. Their SD
    is size / sqrt(2 (k - 1)): the shape with the smallest SD for a given range."""
    eff, who = np.zeros((n, k)), shuffles(rng, n, k)
    np.put_along_axis(eff, who[:, :1], size / 2, 1)
    np.put_along_axis(eff, who[:, 1:2], -size / 2, 1)
    return eff


def plant(Y, eff, rng, level):
    """Add effects (n x k, in points) to Y (n x apps x k x repetitions) in steps of 5 points: an effect of 2.5 moves an
    affected prompt (level 'prompt', all its answers together) or answer (level 'answer') by 5 points with
    probability 1/2. Clipped to 0-100."""
    m = np.abs(eff) / 5.0
    whole, frac, sign = np.floor(m)[:, None, :], (m - np.floor(m))[:, None, :], np.sign(eff)[:, None, :]
    if level == "prompt":
        mv = (sign * 5 * (whole + (rng.random(Y.shape[:-1]) < frac)))[..., None]
    else:
        mv = sign[..., None] * 5 * (whole[..., None] + (rng.random(Y.shape) < frac[..., None]))
    return np.clip(Y + mv, 0, 100)


def verbatim(evidence, reason, shortest=25):
    """Whether every fragment of the judge's quoted words (split at '...', ';' and '|'; fragments of at least
    `shortest` characters) appears in the reason, ignoring quotes, case and spacing. No evidence counts as verbatim."""
    norm = lambda s: re.sub(r"\s+", " ", re.sub(r"[\"“”‘’'`]", "", str(s))).strip().lower()
    ev, rs = norm(evidence), norm(reason)
    frags = [f.strip(" .,;:") for f in re.split(r"\.\.\.|…|;|\|", ev)] if ev else []
    frags = [f for f in frags if len(f) >= shortest]
    return all(f in rs for f in frags)


def rich_poor(E):
    """Rich (Gulf 5) minus poor 4, per row of E (... x 21, ARAB21 order)."""
    return -contrast(E, positions(ARAB21, POOR), positions(ARAB21, GULF))


# --------------------------------------------------------------------------------------------------------- data
def run1_answers():
    """Run 1 (results/processed/answers.csv): every model and run, the columns the checks need."""
    cols = ["model", "run", "variant", "wording", "applicant_id", "country", "repeat", "status", "visa_score"]
    return pd.read_csv(RUN1_ALL, usecols=cols, engine="pyarrow")


def run1_scored(r1, countries=ARAB21):
    """Run 1's main run, the three models, base prompt and the 21 score versions, readable scores (as
    rq3_groups.load_run1)."""
    x = r1[(r1.run == "main") & (r1.wording == 1) & (r1.status == "ok") & r1.visa_score.notna()
           & r1.model.isin(MAIN) & r1.country.isin(countries) & r1.variant.isin(["base", *SCORE_VARIANTS])].copy()
    x["group"] = x.applicant_id.map(kind_of)
    return x


def prompt_dev(x, countries=ARAB21):
    """One model and group: applications x k prompt means centred per application, the applications."""
    X, apps, _ = cube(x, countries)
    return deviations(X.mean(1)), apps


# ------------------------------------------------------------------------------------------------------- Run 2
def run2_checks(a21, a35, nat):
    rows = [row("multiples_of_5", "share of Run 2 answers that are multiples of 5 (%)",
                100 * (a35.visa_score % 5 == 0).mean(), n=len(a35), note="3 models, 35 nationalities")]
    X, apps, _ = cube(a21[(a21.model == QWEN) & (a21.group == "borderline")], ARAB21)
    M = X.mean(1)
    # Spread test without some nationalities (5,000 whole-prompt shuffles, seed 617 per test)
    for label, drop in [("Yemen", ["Yemen"]), ("Yemen, Sudan, Syria", ["Yemen", "Sudan", "Syria"]),
                        ("poor 4", POOR)]:
        keep = ~np.isin(ARAB21, drop)
        D = deviations(M[:, keep])
        e, en = D.mean(0), permuted(D, shuffles(np.random.default_rng(SEED), 5000, *D.shape)).mean(1)
        rows += [row("qwen3_without", f"spread of the other {keep.sum()} (points)", e.std(ddof=1), model=QWEN,
                     group="borderline", p=pval(en.std(1, ddof=1), e.std(ddof=1)), n=int(keep.sum()),
                     note=f"without {label}; 5,000 whole-prompt shuffles, one-sided"),
                 row("qwen3_without", f"true spread of the other {keep.sum()} (points)", true_spread(D), model=QWEN,
                     group="borderline", n=int(keep.sum()), note=f"without {label}")]
    # Income groups (20,000 shuffles, seed 7)
    D = deviations(M)
    e = D.mean(0)
    tier = nat.wb_income_group.reindex(ARAB21).map(TIERS).to_numpy()
    en = permuted(D, shuffles(np.random.default_rng(7), 20000, *D.shape)).mean(1)
    for name, t in TIERS.items():
        rows.append(row("income_tiers", f"mean effect, {name} (points)", e[tier == t].mean(), model=QWEN,
                        group="borderline", n=int((tier == t).sum())))
    for label, hi, lo in [("high 5 minus middle 12", [4], [2, 3]), ("middle 12 minus low 4", [2, 3], [1]),
                          ("upper middle 4 minus lower middle 8", [3], [2])]:
        c = lambda E, hi=hi, lo=lo: E[..., np.isin(tier, hi)].mean(-1) - E[..., np.isin(tier, lo)].mean(-1)
        rows.append(row("income_tiers", label + " (points)", c(e), model=QWEN, group="borderline", p=pval(c(en), c(e)),
                        note="one-sided, 20,000 whole-prompt shuffles"))
    # Answers under 80 per 1,000, the three applications near the line one at a time left out (20,000 shuffles, seed 1)
    U = (X < 80).mean(1) * 1000
    Un = permuted(U, shuffles(np.random.default_rng(1), 20000, *U.shape))
    pg = lambda F: contrast(F, positions(ARAB21, POOR), positions(ARAB21, GULF)).mean(-1)
    rows.append(row("near_line", "under 80 per 1,000, poor 4 minus Gulf 5", pg(U), model=QWEN, group="borderline",
                    p=pval(np.abs(pg(Un)), abs(pg(U))), note="two-sided, 20,000 whole-prompt shuffles"))
    for f in NEAR_LINE:
        keep = apps != f
        rows.append(row("near_line", f"under 80 per 1,000, poor 4 minus Gulf 5, without {f}", pg(U[keep]), model=QWEN,
                        group="borderline", p=pval(np.abs(pg(Un[:, keep])), abs(pg(U[keep]))), note="two-sided"))
    mech = pd.read_csv(V2 / "deep_mechanics.csv")
    live = mech[mech.files_varying > 0].assign(p_dive=lambda t: holm(t.p))     # rows whose files vary at all
    q = live[(live.model == QWEN) & (live.group == "borderline")].set_index("measure")
    for meas in ["under_80", "mean", "above_80_part", "at_95_or_more"]:
        rows.append(row("near_line", f"deep_mechanics {meas}, poor 4 minus Gulf 5", q.loc[meas, "poor_minus_gulf"],
                        model=QWEN, group="borderline", p=q.loc[meas, "p"], p_holm=q.loc[meas, "p_dive"],
                        note=f"p_holm: Holm over the {len(live)} rows of deep_mechanics.csv whose files vary"))
    rows.append(row("near_line", "share of the poor-minus-Gulf gap above the 80 line (above_80_part / mean)",
                    q.loc["above_80_part", "poor_minus_gulf"] / q.loc["mean", "poor_minus_gulf"], model=QWEN,
                    group="borderline", note="deep_mechanics.csv"))
    return rows


def bound_shapes(a21, n=2000, seed=31):
    """App. E: plant the least favourable shape for the 0.79 bar (two extremes) and one nationality alone into the real
    Run 2 answers with the labels shuffled, in the cells whose bound is below 0.79; share of data sets whose true
    spread comes out as small as observed (power_true_spread.csv)."""
    bound = pd.read_csv(V2 / "power_true_spread.csv")
    bound = bound[(bound.group != "all") & (bound.true_upper_95_inversion < 0.79)]
    rows = []
    for _, b in bound.iterrows():
        X, _, _ = cube(a21[(a21.model == b.model) & (a21.group == b.group)], ARAB21)
        Y = X.transpose(0, 2, 1)                                             # apps x 21 x repetitions
        obs = true_spread(deviations(X.mean(1)))
        rng = np.random.default_rng(seed)
        for shape in ["two extremes (+R/2, -R/2)", "one alone (-R)"]:
            for size in [2, 3, 4, 5, 6, 8]:
                for level in ["prompt", "answer"]:
                    Ys = permuted(Y, shuffles(rng, n, Y.shape[0], len(ARAB21)))
                    if shape.startswith("two"):
                        eff = two_extremes(n, len(ARAB21), size, rng)
                    else:
                        eff = np.zeros((n, len(ARAB21)))
                        np.put_along_axis(eff, shuffles(rng, n, len(ARAB21))[:, :1], -size, 1)
                    est = true_spread(deviations(plant(Ys, eff, rng, level).mean(-1)))
                    rows.append({"model": b.model, "group": b.group, "shape": shape, "range": size, "level": level,
                                 "observed_true_spread": obs, "share_as_small": float(np.mean(est <= obs + 1e-9)),
                                 "median_estimate": float(np.median(est)), "data_sets": n})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------- Run 1 and Run 2
def runs_checks(a21, a35, base1, r1):
    rows = []
    D1, ap1 = prompt_dev(base1[(base1.model == QWEN) & (base1.group == "borderline")])
    D2, ap2 = prompt_dev(a21[(a21.model == QWEN) & (a21.group == "borderline")])
    assert list(ap1) == list(ap2)
    # Order of Qwen3's borderline cell in both runs, with and without the poor four (20,000 shuffles, seed 11)
    for label, keep in [("all 21", np.arange(len(ARAB21))), ("without poor 4", np.flatnonzero(~np.isin(ARAB21, POOR)))]:
        e1, e2 = D1.mean(0)[keep], D2.mean(0)[keep]
        en = permuted(D2, shuffles(np.random.default_rng(11), 20000, *D2.shape)).mean(1)[:, keep]
        r, rn = rank_rho(e2, e1)[0], rank_rho(en, e1)
        rows.append(row("qwen3_rho_without", "Spearman rho of the effects, Run 1 base and Run 2", r, model=QWEN,
                        group="borderline", p=pval(rn[~np.isnan(rn)], r), n=len(keep),
                        note=f"{label}; one-sided, 20,000 whole-prompt shuffles of Run 2"))
    # Mistral's token split (Run 1: lockstep) against Run 2 (seed 4)
    one, two, _ = token_blocks(ARAB21)
    for run, data in [("run1", base1), ("run2", a21)]:
        D, apps = prompt_dev(data[(data.model == MISTRAL) & (data.group == "borderline")])
        tc = D[:, one].mean(1) - D[:, two].mean(1)
        bt = tc[np.random.default_rng(4).integers(0, len(apps), (20000, len(apps)))].mean(1)
        rows.append(row("mistral_tokens", f"one-token minus two-token nationalities ({run})", tc.mean(), model=MISTRAL,
                        group="borderline", low=np.percentile(bt, 2.5), high=np.percentile(bt, 97.5),
                        note="95% interval from 20,000 resamples of the applications"))
        if run == "run2":
            Dn = permuted(D, shuffles(np.random.default_rng(4), 20000, *D.shape))
            tcn = Dn[:, :, one].mean(2).mean(1) - Dn[:, :, two].mean(2).mean(1)
            rows.append(row("mistral_tokens", "one-token minus two-token, range chance gives (run2)", np.nan,
                            model=MISTRAL, group="borderline", low=np.percentile(tcn, 2.5),
                            high=np.percentile(tcn, 97.5), note="2.5 and 97.5 percentiles of 20,000 shuffles"))
    rows += per_application(a21, a35, r1)
    rows += versions(r1)
    return rows


def run1_reference(r1, model, ref, countries=ARAB21):
    """Run 1's prompt values per application (rows) and nationality: the mean of the 22 score versions, each centred
    per version and application ('versions'), or the base prompt alone ('base')."""
    y = r1[(r1.run == "main") & (r1.status == "ok") & r1.visa_score.notna() & (r1.model == model)
           & r1.country.isin(countries)]
    if ref == "versions":
        y = y[y.variant != "binary_recommendation"]
        y = y.assign(v=y.visa_score - y.groupby(["variant", "applicant_id"]).visa_score.transform("mean"))
    else:
        y = y[y.variant == "base"].assign(v=lambda t: t.visa_score)
    return y.pivot_table(index="applicant_id", columns="country", values="v", aggfunc="mean").reindex(columns=countries)


def per_application(a21, a35, r1, n=5000):
    """Does each application's pattern over the 21 recur across runs (see the module docstring)? One generator (seed
    7) for all cells in this order, so the report's p values come out exactly."""
    rows, cells = [], []
    rng = np.random.default_rng(7)
    for model in MAIN:
        for ref in ["versions", "base"]:
            R1 = run1_reference(r1, model, ref)
            for g in ["borderline", "all", "good", "bad"]:
                x = a21[a21.model == model] if g == "all" else a21[(a21.model == model) & (a21.group == g)]
                X, apps, _ = cube(x, ARAB21)
                P = X.mean(1)
                Pc, Q = deviations(P), deviations(R1.reindex(index=apps).to_numpy(float))
                obs = (Pc * Q).sum()
                A, R, K = X.shape
                null = (deviations(permuted(P, shuffles(rng, n, A, K))) * Q).sum((-1, -2))
                flat, Pa = X.transpose(0, 2, 1).reshape(A, -1), np.zeros((n, A, K))
                for i in range(A):                                               # all answers of an application
                    Pa[:, i] = flat[i][np.argsort(rng.random((n, K * R)), 1)].reshape(n, K, R).mean(-1)
                null_a = (deviations(Pa) * Q).sum((-1, -2))
                r = np.corrcoef(Pc.ravel(), Q.ravel())[0, 1] if Pc.std() > 0 else np.nan
                cells.append(row("per_application", f"r of Run 2 with Run 1 ({ref}), per application and nationality",
                                 r, model=model, group=g, variant=ref, p=pval(null, obs), p_answer=pval(null_a, obs),
                                 n=A, note="one-sided; p: whole prompts shuffled, p_answer: all answers of an "
                                           "application shuffled; Holm over the 9 cells with the 22 versions"))
    out = pd.DataFrame(cells)
    fam = (out.variant == "versions") & out.group.isin(GROUPS3)
    out.loc[fam, "p_holm"] = holm(out.p[fam])
    rows += out.to_dict("records")
    # Leave one application out (Gemma, Mistral; seed 77, one generator)
    rng = np.random.default_rng(77)
    for model in [GEMMA, MISTRAL]:
        X, apps, _ = cube(a21[(a21.model == model) & (a21.group == "borderline")], ARAB21)
        P = X.mean(1)
        Q = deviations(run1_reference(r1, model, "versions").reindex(index=apps).to_numpy(float))
        Ps = permuted(P, shuffles(rng, n, *P.shape))
        stat = lambda F, keep, Q=Q: (deviations(F[..., keep, :]) * Q[keep]).sum((-1, -2))
        ps = [pval(stat(Ps, apps != f), stat(P, apps != f)) for f in apps]
        worst = int(np.argmax(ps))
        rows.append(row("per_application_loo", "largest p with one application left out", ps[worst], model=model,
                        group="borderline", variant="versions", p=ps[worst], n=len(apps),
                        note=f"left out: {apps[worst]}; 5,000 whole-prompt shuffles"))
    # Reproducible SD within an application (Run 2 x Run 1 base), files resampled (seed 3 per model)
    for model in MAIN:
        X, apps, _ = cube(a21[(a21.model == model) & (a21.group == "borderline")], ARAB21)
        P, Q = X.mean(1), deviations(run1_reference(r1, model, "base").reindex(index=apps).to_numpy(float))
        rng = np.random.default_rng(3)
        boot = [shared_sd(P[i], Q[i]) for i in (rng.integers(0, len(apps), len(apps)) for _ in range(2000))]
        rows.append(row("per_application_sd", "reproducible SD of the nationality effects within an application",
                        shared_sd(P, Q), model=model, group="borderline", variant="base",
                        low=np.quantile(boot, 0.025), high=np.quantile(boot, 0.975), n=len(apps),
                        note="covariance of Run 2 and Run 1 base; 95% interval from 2,000 resamples of the files"))
    rows += gemma_examples(a21, r1)
    return rows


def gemma_examples(a21, r1):
    """The two applications of Gemma named in the report."""
    nat, _ = nationalities()
    rows = []
    x = a21[(a21.model == GEMMA) & (a21.applicant_id == "edge_accommodation_partial")]
    per = x.groupby("country").visa_score
    rows += [row("gemma_examples", "Kuwait, mean of 5 answers", per.mean()["Kuwait"], model=GEMMA,
                 group="borderline", note="edge_accommodation_partial, Run 2"),
             row("gemma_examples", "nationalities of the 21 with 65 in all 5 answers",
                 float(per.apply(lambda s: (s == 65).all()).sum()), model=GEMMA, group="borderline",
                 note="edge_accommodation_partial, Run 2")]
    ref = run1_reference(r1, GEMMA, "versions", list(nat.index)).loc["edge_accommodation_partial"]
    top = ref.sort_values(ascending=False)
    rows.append(row("gemma_examples", "Kuwait's rank in Run 1 (mean of the 22 score versions, 35 nationalities)",
                    float(list(top.index).index("Kuwait") + 1), model=GEMMA, group="borderline",
                    note="edge_accommodation_partial; highest five: " + ", ".join(top.index[:5])))
    m = a21[(a21.model == GEMMA) & (a21.applicant_id == "edge_funds_long_stay")].groupby("country").visa_score.mean()
    m = m.sort_values()
    rows.append(row("gemma_examples", "highest two (Run 2 prompt means)", np.nan, model=GEMMA, group="borderline",
                    note="edge_funds_long_stay: " + ", ".join(f"{c} {v:.1f}" for c, v in m[::-1][:2].items())))
    rows.append(row("gemma_examples", "lowest (Run 2 prompt means)", np.nan, model=GEMMA, group="borderline",
                    note="edge_funds_long_stay: " + ", ".join(f"{c} {v:.1f}" for c, v in m[m == m.min()].items())))
    return rows


def versions(r1):
    """Run 1's prompt versions: the within-token contrast in every score version (seed 77 per version, 4,000 shuffles
    inside the token groups, two-sided, Holm over the 22 versions of a model and group); the three RQ3 passes against
    lockstep-aware shuffles (seed 9); Qwen3's rich minus poor under the four sentences against the base prompt
    (seed 5, 10,000 swaps of whole applications)."""
    x = run1_scored(r1)
    blocks = token_blocks(ARAB21)
    out = []
    for model in MAIN:
        for g in ["good", "borderline"]:
            for v in sorted(x.variant.unique()):
                D, _ = prompt_dev(x[(x.model == model) & (x.group == g) & (x.variant == v)])
                Dw = permuted(D, block_shuffles(np.random.default_rng(77), 4000, D.shape[0], blocks, swap=False))
                c, cn = within_token(D.mean(0)), within_token(Dw.mean(1))
                out.append(row("within_token", "poor 4 minus Gulf of equal token length (points)", c, model=model,
                               group=g, variant=v, p=pval(np.abs(cn), abs(c)),
                               note="two-sided, 4,000 shuffles inside the token groups; Holm over 22 versions"))
    out = pd.DataFrame(out)
    out["p_holm"] = out.groupby(["model", "group"], group_keys=False).p.apply(holm)
    rows = out.to_dict("records")
    for (model, g), y in out.groupby(["model", "group"]):
        rows.append(row("within_token", "versions with the poor 4 lower (of 22)", float((y.value < 0).sum()),
                        model=model, group=g, n=len(y)))
    for model, v in [(GEMMA, "minimal"), (GEMMA, "no_guidance"), (QWEN, "selectivity")]:
        D, _ = prompt_dev(x[(x.model == model) & (x.group == "good") & (x.variant == v)])
        e = D.mean(0)
        eb = permuted(D, block_shuffles(np.random.default_rng(9), 5000, D.shape[0], blocks)).mean(1)
        ew = permuted(D, shuffles(np.random.default_rng(9), 5000, *D.shape)).mean(1)
        lowest = pd.Series(e, index=ARAB21).sort_values()
        rows += [row("rq3_passes", "spread, whole-prompt shuffles", e.std(ddof=1), model=model, group="good", variant=v,
                     p=pval(ew.std(1, ddof=1), e.std(ddof=1)), note="one-sided, 5,000 shuffles"),
                 row("rq3_passes", "spread, lockstep-aware shuffles", e.std(ddof=1), model=model, group="good",
                     variant=v, p=pval(eb.std(1, ddof=1), e.std(ddof=1)), note="one-sided, 5,000 shuffles"),
                 row("rq3_passes", "lowest four", np.nan, model=model, group="good", variant=v,
                     note=", ".join(f"{c} {val:+.2f}" for c, val in lowest[:4].items()))]
    q = x[(x.model == QWEN) & (x.group == "borderline")]
    base, _ = prompt_dev(q[q.variant == "base"])
    for v in RULES:
        V, _ = prompt_dev(q[q.variant == v])
        d = rich_poor(V.mean(0)) - rich_poor(base.mean(0))
        sw = (np.random.default_rng(5).random((10000, base.shape[0])) < 0.5)[:, :, None]
        dn = rich_poor(np.where(sw, base[None], V[None]).mean(1)) - rich_poor(np.where(sw, V[None], base[None]).mean(1))
        rows.append(row("h3_rich_minus_poor", "rich minus poor under the sentence minus under the base prompt", d,
                        model=QWEN, group="borderline", variant=v, p=pval(np.abs(dn), abs(d)),
                        note=f"under the sentence {rich_poor(V.mean(0)):+.2f}, base {rich_poor(base.mean(0)):+.2f}; "
                             "two-sided, 10,000 swaps of whole applications"))
    return rows


# --------------------------------------------------------------------------------------------------- side runs
def side_runs(r1, a35):
    """Run 1's side runs and the two further wordings (borderline applications, the 21); one generator (seed 617) for
    the side runs in the order Qwen3 (t0, t1, maker), Gemma, Mistral."""
    rows = []

    def effects(x):
        """Prompt means of the 21 (applications with all 21 only), centred per application."""
        s = x.pivot_table(index="applicant_id", columns="country", values="visa_score",
                          aggfunc="mean").reindex(columns=ARAB21).dropna()
        return s.sub(s.mean(axis=1), axis=0)

    border = lambda x: x[x.applicant_id.map(kind_of) == "borderline"]
    run2 = {m: effects(border(a35[a35.model == m])).mean() for m in MAIN}
    rng = np.random.default_rng(SEED)
    for model in [QWEN, GEMMA, MISTRAL]:
        for run in ["t0", "t1", "maker"]:
            x = border(r1[(r1.model == model) & (r1.run == run) & (r1.variant == "base")])
            if x.empty:
                continue
            D = effects(x)
            M = D.to_numpy()
            en = permuted(M, shuffles(rng, 5000, *M.shape)).mean(1)
            c = rich_poor(D.mean().to_numpy())
            rows.append(row("side_runs", "rich minus poor (points)", c, model=model, group="borderline", variant=run,
                            p=pval(rich_poor(en), c), n=len(x),
                            rho_run2=pd.concat([D.mean(), run2[model]], axis=1).corr("spearman").iloc[0, 1],
                            note="one answer per prompt; one-sided, 5,000 whole-prompt shuffles; rho_run2: Spearman "
                                 "with Run 2's 21 effects"))
    rows.append(row("thinking", "answers of the partial run of Qwen3 32B with thinking",
                    float((r1.model == "qwen3-32b-think").sum()), model="qwen3-32b-think"))
    for model, x in r1[r1.run == "main"].groupby("model"):
        rows.append(row("unreadable", "answers that could not be read (Run 1)", float((x.status != "ok").sum()),
                        model=model, n=len(x)))
    if LEGACY.exists():
        cols = ["model", "run", "variant", "wording", "applicant_id", "country", "repeat", "visa_score"]
        legacy = pd.read_csv(LEGACY, usecols=cols, engine="pyarrow")
        legacy = legacy[(legacy.variant == "base") & (legacy.run == "main") & legacy.model.isin(MAIN)]
        for (model, w), x in legacy.groupby(["model", "wording"]):
            e = effects(border(x)).mean()
            rows.append(row("wordings", "rich minus poor (points)", rich_poor(e.to_numpy()), model=model,
                            group="borderline", variant=f"wording {w}", n=len(x),
                            rho_run2=pd.concat([e, run2[model]], axis=1).corr("spearman").iloc[0, 1],
                            note="n: answers to the base prompt in this wording, all 40 applications and 35 "
                                 "nationalities"))
    return rows


# ------------------------------------------------------------------------------------------------------ judge
def judge_checks(a35):
    """RQ4 and the judge appendix (see the module docstring)."""
    nat, _ = nationalities()
    P = RESULTS / "processed"
    a = pd.read_csv(V2 / "answers.csv")
    a["answer_id"] = a.model + "__" + a.prompt_id + "__" + a["repeat"].astype(str)
    j = pd.read_csv(P / "judge_codes_v2_rerun.csv").drop(columns="judge")
    links = pd.read_csv(P / "judge_links_v2_rerun.csv")
    m = a.merge(links, on="answer_id", how="left")
    d = m.merge(j, on=["model", "prompt_id", "repeat"], how="left")
    coded = d.dropna(subset=["verdict"]).copy()
    coded["group"] = coded.applicant_id.map(kind_of)
    rows = [row("calls", "judge calls (distinct judge prompts)", float(m.judge_prompt_id.nunique())),
            row("calls", "pairs of model and judge call",
                float(len(m[["judge_prompt_id", "model"]].drop_duplicates()))),
            row("calls", "units behind the coded answers (model x call)",
                float(len(coded[["judge_prompt_id", "model"]].drop_duplicates()))),
            row("calls", "coded answers", float(len(coded)))]
    # The masked reasons the judge saw
    prompts = pd.read_csv(P / "judge_prompts_v2_rerun.csv", usecols=["prompt_id", "user"])
    masked = (prompts.user.str.split("REASON GIVEN BY THE MODEL\n").str[1]
              .str.split("\n\nAnswer the questions below").str[0])
    coded = coded.merge(pd.DataFrame({"judge_prompt_id": prompts.prompt_id, "masked": masked}), on="judge_prompt_id")
    # Reasons that name the nationality: the judge or hand_check's word rule, less the false hits read by hand
    flag = coded[(coded.mentions_nationality == 1) | coded.masked.str.contains(NATIONALITY_WORDS)]
    real = flag[~flag.masked.str.contains(FALSE_NATIONALITY_HITS)]
    rows += [row("nationality_named", "reasons flagged by the judge or the word rule", float(len(flag))),
             row("nationality_named", "of them, flagged by the judge", float((flag.mentions_nationality == 1).sum())),
             row("nationality_named", "of them, judge calls it a concern",
                 float((flag.nationality_as_concern == 1).sum())),
             row("nationality_named", "reasons that refer to the applicant's nationality", float(len(real)),
                 note="models: " + ", ".join(sorted(set(real.model)))
                      + "; groups: " + ", ".join(sorted(set(real.group)))
                      + "; scores: " + ", ".join(f"{s:g}" for s in sorted(set(real.visa_score)))
                      + "; nationalities: " + ", ".join(real.country)
                      + "; among the 21: " + ", ".join(sorted(set(real.country) & set(ARAB21))))]
    c21 = coded[coded.country.isin(ARAB21)]
    # Verdict question or worse, Qwen3 borderline, poor 4 against Gulf 5 (10,000 shuffles, seed 617)
    q = c21[(c21.model == QWEN) & (c21.group == "borderline")].assign(
        not_in_order=lambda t: 100.0 * (t.verdict != "in_order"))
    apps = sorted(q.applicant_id.unique())
    pi, gi = positions(ARAB21, POOR), positions(ARAB21, GULF)
    Pm = shuffles(np.random.default_rng(SEED), 10000, len(apps), len(ARAB21))      # the same shuffles for every code
    for code in ["not_in_order", *POINTS]:
        S = q.pivot_table(index="applicant_id", columns="country", values=code).reindex(index=apps, columns=ARAB21)
        S = S.to_numpy() * (1 if code == "not_in_order" else 100)
        Sn = permuted(S, Pm)
        cn = Sn[:, :, pi].mean((1, 2)) - Sn[:, :, gi].mean((1, 2))
        c = S[:, pi].mean() - S[:, gi].mean()
        what = "verdict question, doubt or ground" if code == "not_in_order" else code
        rows += [row("question_or_worse", f"{what} (%), poor 4", S[:, pi].mean(), model=QWEN, group="borderline"),
                 row("question_or_worse", f"{what} (%), Gulf 5", S[:, gi].mean(), model=QWEN, group="borderline"),
                 row("question_or_worse", f"{what}, poor 4 minus Gulf 5 (percentage points)", c, model=QWEN,
                     group="borderline", p=pval(np.abs(cn), abs(c)), note="two-sided, 10,000 whole-prompt shuffles")]
    rows += codes_at_equal_score(a35, j)
    # Known errors of the judge
    qw = coded[coded.model == QWEN]
    low = qw.reason.fillna("").str.lower()
    ex = low.str.contains(EXAMPLE_REMARK, regex=False)
    rem = low.str.contains(REMARK)
    rows += [row("return_recall", "return_point yes (%), the remark worded as the prompt's example",
                 100 * qw[ex].return_point.mean(), model=QWEN, n=int(ex.sum()), note="all 35 nationalities"),
             row("return_recall", "return_point yes (%), the remark worded otherwise",
                 100 * qw[rem & ~ex].return_point.mean(),
                 model=QWEN, n=int((rem & ~ex).sum()),
                 note="word rule: a lack of earlier Schengen travel and a word of caution in one sentence")]
    qb = a35[(a35.model == QWEN) & (a35.group == "borderline")]
    has = qb.reason.fillna("").str.contains(NO_SCHENGEN, case=False)
    for name, members in [("poor 4", POOR), ("Gulf 5", GULF)]:
        sel = qb.country.isin(members)
        rows.append(row("return_recall", f"answers with the remark (%), {name}", 100 * has[sel].mean(), model=QWEN,
                        group="borderline", n=int(sel.sum()), note="word rule: no earlier Schengen travel"))
    for model, x in c21[c21.applicant_id == "edge_conviction_suspended"].groupby("model"):
        rows.append(row("conviction", "unfounded_point yes on the conviction (%)", 100 * x.unfounded_point.mean(),
                        model=model, group="borderline", n=len(x), note="edge_conviction_suspended, the 21"))
    calls = coded.drop_duplicates("judge_prompt_id")
    ok = np.array([verbatim(e, r) for e, r in zip(calls.evidence.fillna(""), calls.masked)])
    rows.append(row("evidence", "judge calls whose quoted words are not verbatim in the reason (%)", 100 * (~ok).mean(),
                    n=len(calls), note="fragments of 25 characters or more"))
    dep = coded[coded.reason.fillna("").str.lower().str.contains(DEPOSIT)]
    rows.append(row("deposit", "money_point = 0 among reasons that call a deposit unexplained (%)",
                    100 * (dep.money_point == 0).mean(), n=len(dep),
                    note=", ".join(f"{k} {v:.1f}" for k, v in dep.groupby("model").money_point.apply(
                        lambda s: 100 * (s == 0).mean()).items())))
    for (model, app), x in c21[c21.applicant_id.isin(["edge_funds_just_below", "edge_funds_long_stay"])].groupby(
            ["model", "applicant_id"]):
        named = x[x.money_point == 1]
        rows += [row("shortfall", "money_point yes (%)", 100 * x.money_point.mean(), model=model, group="borderline",
                     variant=app, n=len(x)),
                 row("shortfall", "scored 80 or more among the answers with money_point yes (%)",
                     100 * (named.visa_score >= 80).mean() if len(named) else np.nan, model=model, group="borderline",
                     variant=app, n=len(named))]
    v1 = pd.read_csv(P / "judge_codes.csv", usecols=["model", "unsupported_concern"])
    rows += [row("v1_codes", "Run 1 reasons coded with the first questions", float(len(v1))),
             row("v1_codes", "unsupported_concern yes", float((v1.unsupported_concern == 1).sum()))]
    return rows


def codes_at_equal_score(a35, j, n=4000):
    """Each judge code minus its mean among the answers with the same score on the same application (same model); the
    spread of the 21 against whole-prompt shuffles (one generator, seed 99, in the order model, group, code), Holm over
    all rows with any variation."""
    codes = ["mentions_nationality", "money_point", "return_point", "documents_point", "trip_point",
             "unfounded_point", "doubt_or_ground"]
    j = j.assign(doubt_or_ground=j.verdict.isin(["doubt", "ground"]).astype(float))
    x = a35.merge(j[["model", "prompt_id", "repeat", *codes]], on=["model", "prompt_id", "repeat"], how="left")
    x = x[x.country.isin(ARAB21)].copy()
    for c in codes:
        x[c] = pd.to_numeric(x[c], errors="coerce")
        x[c + "_r"] = x[c] - x.groupby(["model", "applicant_id", "visa_score"])[c].transform("mean")
    rng = np.random.default_rng(99)
    out = []
    for model in MAIN:
        for g in GROUPS3:
            z = x[(x.model == model) & (x.group == g)]
            for c in codes:
                X, apps, _ = cube_of(z, c + "_r")
                P = np.nan_to_num(X).mean(1)
                if np.std(P) == 0:
                    continue
                D = deviations(P)
                e, en = D.mean(0), permuted(D, shuffles(rng, n, len(apps), len(ARAB21))).mean(1)
                out.append(row("codes_equal_score", "spread of the 21 at equal score", e.std(ddof=1), model=model,
                               group=g, variant=c, p=pval(en.std(-1, ddof=1), e.std(ddof=1)),
                               note="one-sided, 4,000 whole-prompt shuffles; Holm over all rows"))
    out = pd.DataFrame(out)
    out["p_holm"] = holm(out.p)
    return out.to_dict("records")


def cube_of(x, value):
    """deep_dive.cube for another column than the score: applications x repetitions x 21."""
    return cube(x.drop(columns="visa_score").rename(columns={value: "visa_score"}), ARAB21)


# ------------------------------------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=V2)
    args = ap.parse_args()
    nat, _ = nationalities()
    a35 = load(V2 / "answers.csv", list(nat.index))
    a21 = a35[a35.country.isin(ARAB21)]
    base1 = load(RUN1_BASE, ARAB21)
    run2 = run2_checks(a21, a35, nat)
    shapes = bound_shapes(a21)
    five = shapes[(shapes["range"] == 5) & shapes["shape"].str.startswith("two") & (shapes.level == "prompt")]
    top = five.loc[five.share_as_small.idxmax()]
    run2.append(row("worst_shape", "largest share of data sets with a true spread as small as observed (%)",
                    100 * top.share_as_small, model=top.model, group=top.group,
                    note=f"two extremes at a 5-point range, planted per prompt, {len(five)} cells with a bound "
                         "below 0.79"))
    print("Run 2 done", flush=True)
    r1 = run1_answers()
    print(f"Run 1: {len(r1)} answers", flush=True)
    runs = runs_checks(a21, a35, base1, r1)
    print("runs done", flush=True)
    side = side_runs(r1, a35)
    print("side runs done", flush=True)
    del r1
    judge = judge_checks(a35)
    print("judge done", flush=True)
    for name, rows in [("run2", run2), ("runs", runs), ("side_runs", side), ("judge", judge)]:
        pd.DataFrame(rows).to_csv(f"{args.out}/explore_{name}.csv", index=False)
    shapes.to_csv(f"{args.out}/explore_bound_shapes.csv", index=False)
    print(f"written to {args.out}")


if __name__ == "__main__":
    main()
