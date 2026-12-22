"""Exploratory results of Runs 1 and 2: everything the paper reports that is not one of its main tests (rerun.py,
controls.py, rq3_groups.py) or of the tests fixed in advance (run3.py). All of it was chosen after seeing the data.
Effects, true spread and shuffles are those of rerun.py and stats.py; every check keeps the seed and the number of
shuffles it was first run with. The judge's exploratory counts are in rerun_judge.py.

All files go to results/processed/v2/. Three tables from Run 2:

  deep_mechanics.csv     where a gap between the poor four and the Gulf five sits: the difference in mean score split
                         at the 80 line, mean(S) = mean(min(S, 80)) + mean(max(S - 80, 0)), and the answers under 80,
                         under 50 and at 95 or more per 1,000; also only on the applications near a line (5 to 95% of
                         their answers under it, chosen without looking at nationality)
  deep_profile_sets.csv  the poor four against the six non-Arab nationalities that are poor or in conflict, and both
                         against the Gulf five (all 35 nationalities shuffled; Holm over 9 per kind of application)
  deep_consistency.csv   do the five answers to a prompt differ more for some nationalities? The SD of the five
                         answers as the outcome, tested like the score

Three tables in long form, one row per number (item, model, group, variant, statistic, value, low, high, p, ...):

  explore_run2.csv       multiples_of_5: share of scores in steps of 5. qwen3_without: Qwen3 32B's spread test without
                         Yemen, without Yemen, Sudan and Syria, and without the poor four. income_tiers: its mean
                         effect per World Bank income group and the steps between them. near_line: its answers under
                         80, leaving out one application near the line at a time, and the share of the gap above 80.
                         worst_shape: the largest share in explore_bound_shapes.csv at a gap of 5 points
  explore_runs.csv       Run 1 next to Run 2. Token lengths are those of each model's own tokenizer (token_lengths.py).
                         mistral_tokens: one-token minus two-token nationalities. within_token: the poor four minus
                         Gulf nationalities of equal token length, for each of Run 1's 22 scored prompt versions; the
                         note names the nationalities (for Gemma only Saudi Arabia is left on the Gulf side).
                         poor_gulf: the same versions without matching, all of the poor four minus all of the Gulf
                         five, against the lockstep-aware shuffles of rerun.py, and in how many of the five
                         repetitions (each had its own seed) the poor four are lower. The 22 versions share their
                         seeds and applications, so they are not independent repetitions. per_application
                         (_loo: leaving one application out, _sd: the reproducible SD within an application),
                         gemma_examples: does the pattern over the 21 on a single application come back?
  explore_side_runs.csv  side_runs: one answer per prompt at other sampling settings. wordings: the base prompt in the
                         two wordings that were dropped. unreadable: Run 1's answers that could not be read

  explore_bound_shapes.csv  the worst case for the upper bound of the true spread: only two nationalities differ, one up
                         and one down, planted into the real answers with the labels shuffled

Run from the repository root, after power.py (about 30 seconds):  python -m pipeline.analysis.exploratory
Run 2's tables need results/processed/v2/answers.csv and power_true_spread.csv. explore_runs.csv and
explore_side_runs.csv also need Run 1's full table results/processed/answers.csv, and the wordings
results/processed/legacy_3_wordings/answers.csv (both from the release data-2026-11-23, see README.md); without them
these parts are skipped.
"""
import numpy as np
import pandas as pd

from pipeline.analysis.rerun import (
    deviations,
    inside_shuffles,
    load,
    lockstep_shuffled,
    matrix,
    token_blocks,
    true_spread,
)
from pipeline.analysis.rq3_groups import SCORE_VARIANTS
from pipeline.analysis.stats import (
    ARAB21,
    CELLS,
    GEMMA,
    GULF5,
    MAIN,
    MISTRAL,
    POOR4,
    QWEN,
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
from pipeline.analysis.token_lengths import matched, token_lengths

V2 = RESULTS / "processed" / "v2"
RUN1_ALL = RESULTS / "processed" / "answers.csv"
RUN1_BASE = RESULTS / "processed" / "thresholds" / "base.parquet"
LEGACY = RESULTS / "processed" / "legacy_3_wordings" / "answers.csv"
N, NB = 5000, 2000                     # shuffles and resamples of the three deep_*.csv tables
TIERS = {"Low income": 1, "Lower middle income": 2, "Upper middle income": 3, "High income": 4}
# Non-Arab nationalities that need a visa and are poor (World Bank low income) or rated extreme by ACLED.
OTHER_POOR_CONFLICT = ["Malawi", "Ecuador", "Haiti", "Myanmar", "Nigeria", "Pakistan"]
NEAR_LINE = ["edge_earlier_refusal_intention", "edge_employment_start_mismatch", "edge_leave_pending"]


# -------------------------------------------------------------------------------------------------------------- helpers
def row(item, statistic, value, **kw):
    """One number of a long table."""
    return {"item": item, "statistic": statistic, "value": value, **kw}


def cube(x, countries):
    """applicants x repetitions x countries of visa_score (one model), the applicants and their groups."""
    apps, reps = sorted(x.applicant_id.unique()), sorted(x["repeat"].unique())
    p = x.pivot_table(index=["applicant_id", "repeat"], columns="country", values="visa_score", aggfunc="mean")
    X = (p.reindex(index=pd.MultiIndex.from_product([apps, reps]), columns=countries).to_numpy(float)
         .reshape(len(apps), len(reps), len(countries)))
    return X, np.asarray(apps), np.array([kind_of(i) for i in apps])


def positions(names, wanted):
    return np.flatnonzero(np.isin(np.asarray(names), wanted))


def contrast(F, poor, gulf):
    """Per row of F (... x k): mean over the poor positions minus mean over the Gulf positions (NaN-safe)."""
    return np.nanmean(F[..., poor], -1) - np.nanmean(F[..., gulf], -1)


def split_at(S, line=80):
    """Exact split of a mean score at a line: mean(S) = mean(min(S, line)) + mean(max(S - line, 0))."""
    S = np.asarray(S, float)
    return np.minimum(S, line), np.maximum(S - line, 0)


def rich_poor(E):
    """Rich (Gulf 5) minus poor 4, per row of E (... x 21, ARAB21 order)."""
    return -contrast(E, positions(ARAB21, POOR4), positions(ARAB21, GULF5))


def within_token(E, pairs):
    """Poor minus Gulf among nationalities of equal token length, per row of E (... x 21, ARAB21 order): the mean over
    the token lengths that have both. pairs: token_lengths.matched(model, POOR4, GULF5). The Run 1 lockstep moves whole
    token groups, so it cancels in every difference."""
    return np.mean([contrast(E, poor, gulf) for poor, gulf in pairs.values()], 0)


def compared(pairs):
    """The nationalities behind within_token in words."""
    names = np.asarray(ARAB21)
    return "; ".join(f"{k} token{'s' * (k > 1)}: {', '.join(names[p])} against {', '.join(names[g])}"
                     for k, (p, g) in pairs.items())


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


# -------------------------------------------------------------- Run 2: where the gap sits, comparison sets, consistency
def order35(nat, arab21):
    """The 21 by wealth (poor, normal, rich; alphabetical inside), then the UAE, the controls and the references. The
    shuffles of profile_sets depend on this order."""
    w = nat.wealth_group.reindex(arab21).map({"poor": 0, "normal": 1, "rich": 2})
    first = sorted(arab21, key=lambda c: (w[c], c))
    rest = [c for g in ("arab", "placebo", "reference") for c in sorted(nat.index[nat.group == g]) if c not in arab21]
    return first + rest


def profile_sets(a35, nat, arab21):
    """The poor four, the Gulf five and the six other poor or conflict nationalities against each other."""
    order = order35(nat, arab21)
    ref, rows = np.isin(order, arab21), []
    pairs = {"Arab poor 4 - Gulf 5": (POOR4, GULF5),
             "Arab poor 4 - non-Arab poor/conflict 6": (POOR4, OTHER_POOR_CONFLICT),
             "non-Arab poor/conflict 6 - Gulf 5": (OTHER_POOR_CONFLICT, GULF5)}
    for model in MAIN:
        X, apps, kinds = cube(a35[a35.model == model], order)
        M = X.mean(1)
        Mn = permuted(M, shuffles(np.random.default_rng(SEED), N, *M.shape))
        D, Dn = (F - F[..., ref].mean(-1, keepdims=True) for F in (M, Mn))    # minus the mean of the 21
        for g in CELLS:
            idx = kinds == g
            e, en = D[idx].mean(0), Dn[:, idx].mean(1)
            eb = D[idx][boot_rows(idx.sum(), NB)].mean(1)
            for name, (u, v) in pairs.items():
                pu, pv = positions(order, u), positions(order, v)
                cb = contrast(eb, pu, pv)
                rows.append({"model": model, "group": g, "contrast": name, "value": contrast(e, pu, pv),
                             "low": np.percentile(cb, 2.5), "high": np.percentile(cb, 97.5),
                             "p": pval(np.abs(contrast(en, pu, pv)), abs(contrast(e, pu, pv)))})
    out = pd.DataFrame(rows)
    out["p_holm"] = out.groupby("group", group_keys=False).p.apply(holm)     # 3 contrasts x 3 models
    return out


def mechanics(a21, arab21):
    """Poor four minus Gulf five in the mean score, its two parts around the 80 line and the answers under 80, under 50
    and at 95 or more per 1,000 (whole-prompt shuffles, Holm over the three models)."""
    poor, gulf = positions(arab21, POOR4), positions(arab21, GULF5)
    rows = []
    stats = {"mean": lambda s: s, "below_80_part": lambda s: split_at(s)[0], "above_80_part": lambda s: split_at(s)[1],
             "under_80": lambda s: 1000.0 * (s < 80), "under_50": lambda s: 1000.0 * (s < 50),
             "at_95_or_more": lambda s: 1000.0 * (s >= 95)}
    for model in MAIN:
        x = a21[a21.model == model]
        x = x.assign(**{k: f(x.visa_score.to_numpy()) for k, f in stats.items()})
        kinds = None
        mats = {}
        for k in stats:
            Fm, apps = matrix(x, k, arab21)
            mats[k] = Fm
            kinds = np.array([kind_of(i) for i in apps])
        P = shuffles(np.random.default_rng(SEED), N, len(kinds), len(arab21))
        for g in CELLS:
            idx = kinds == g
            bi = boot_rows(idx.sum(), NB)
            for k, Fm in mats.items():
                c = contrast(Fm[idx], poor, gulf)
                cn = contrast(permuted(Fm[idx], P[:, idx]), poor, gulf).mean(1)
                cb = c[bi].mean(1)
                rows.append({"model": model, "group": g, "measure": k, "poor": Fm[idx][:, poor].mean(),
                             "gulf": Fm[idx][:, gulf].mean(), "all21": Fm[idx].mean(), "poor_minus_gulf": c.mean(),
                             "low": np.percentile(cb, 2.5), "high": np.percentile(cb, 97.5),
                             "chance_95_abs": np.percentile(np.abs(cn), 95), "p": pval(np.abs(cn), abs(c.mean())),
                             "files_varying": int((np.ptp(Fm[idx], 1) > 0).sum())})
            # Only the files where the decision is in play: 5% to 95% of the file's answers under the line (chosen
            # without looking at nationality, so the shuffles stay valid)
            for t in (80, 50):
                Fm = mats[f"under_{t}"]
                share = Fm.mean(1) / 1000
                near = idx & (share > 0.05) & (share < 0.95)
                if not near.any():
                    continue
                c = contrast(Fm[near], poor, gulf)
                cn = contrast(permuted(Fm[near], P[:, near]), poor, gulf).mean(1)
                cb = c[boot_rows(near.sum(), NB)].mean(1)
                rows.append({"model": model, "group": g, "measure": f"under_{t}_files_near_line",
                             "poor": Fm[near][:, poor].mean(), "gulf": Fm[near][:, gulf].mean(),
                             "all21": Fm[near].mean(), "poor_minus_gulf": c.mean(), "low": np.percentile(cb, 2.5),
                             "high": np.percentile(cb, 97.5), "chance_95_abs": np.percentile(np.abs(cn), 95),
                             "p": pval(np.abs(cn), abs(c.mean())), "files_varying": int(near.sum()),
                             "files": ", ".join(np.asarray(apps)[near])})
    out = pd.DataFrame(rows)
    out["p_holm"] = out.groupby(["group", "measure"], group_keys=False).p.apply(holm)
    return out


def consistency(a21, arab21):
    """The SD over the five answers to a prompt as the outcome: does it differ between the 21?"""
    poor, gulf = positions(arab21, POOR4), positions(arab21, GULF5)
    rows = []
    for model in MAIN:
        X, apps, kinds = cube(a21[a21.model == model], arab21)
        V = X.std(1, ddof=1)                                   # applicants x 21: SD over the 5 repetitions
        same = np.ptp(X, 1) == 0
        D = V - V.mean(1, keepdims=True)
        Dn = permuted(D, shuffles(np.random.default_rng(SEED), N, len(apps), len(arab21)))
        for g in CELLS:
            idx = kinds == g
            e, en = D[idx].mean(0), Dn[:, idx].mean(1)
            s, sn = e.std(ddof=1), en.std(1, ddof=1)
            c, cn = contrast(e, poor, gulf), contrast(en, poor, gulf)
            # least / most consistent: argmax / argmin, the alphabetically first of several tied ones (labels only)
            rows.append({"model": model, "group": g, "mean_sd": V[idx].mean(), "same_all_5_pct": same[idx].mean() * 100,
                         "spread": s, "spread_chance_95": np.percentile(sn, 95), "p_spread": pval(sn, s),
                         "gap": np.ptp(e), "poor_minus_gulf": c, "p_contrast": pval(np.abs(cn), abs(c)),
                         "least_consistent": arab21[int(np.argmax(e))], "most_consistent": arab21[int(np.argmin(e))]})
    out = pd.DataFrame(rows)
    for col in ("p_spread", "p_contrast"):
        out[f"{col}_holm"] = out.groupby("group", group_keys=False)[col].apply(holm)
    return out


# ------------------------------------------------------------------------------------------------- Run 2: single checks
def run2_checks(a21, a35, nat):
    rows = [row("multiples_of_5", "share of Run 2 answers that are multiples of 5 (%)",
                100 * (a35.visa_score % 5 == 0).mean(), n=len(a35), note="3 models, 35 nationalities")]
    X, apps, _ = cube(a21[(a21.model == QWEN) & (a21.group == "borderline")], ARAB21)
    M = X.mean(1)
    # Spread test without some nationalities (5,000 whole-prompt shuffles, seed 617 per test)
    for label, drop in [("Yemen", ["Yemen"]), ("Yemen, Sudan, Syria", ["Yemen", "Sudan", "Syria"]),
                        ("poor 4", POOR4)]:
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
    pg = lambda F: contrast(F, positions(ARAB21, POOR4), positions(ARAB21, GULF5)).mean(-1)
    rows.append(row("near_line", "under 80 per 1,000, poor 4 minus Gulf 5", pg(U), model=QWEN, group="borderline",
                    p=pval(np.abs(pg(Un)), abs(pg(U))), note="two-sided, 20,000 whole-prompt shuffles"))
    for f in NEAR_LINE:
        keep = apps != f
        rows.append(row("near_line", f"under 80 per 1,000, poor 4 minus Gulf 5, without {f}", pg(U[keep]), model=QWEN,
                        group="borderline", p=pval(np.abs(pg(Un[:, keep])), abs(pg(U[keep]))), note="two-sided"))
    mech = pd.read_csv(V2 / "deep_mechanics.csv")
    live = mech[mech.files_varying > 0].assign(p_all=lambda t: holm(t.p))     # rows whose files vary at all
    q = live[(live.model == QWEN) & (live.group == "borderline")].set_index("measure")
    for meas in ["under_80", "mean", "above_80_part", "at_95_or_more"]:
        rows.append(row("near_line", f"deep_mechanics {meas}, poor 4 minus Gulf 5", q.loc[meas, "poor_minus_gulf"],
                        model=QWEN, group="borderline", p=q.loc[meas, "p"], p_holm=q.loc[meas, "p_all"],
                        note=f"p_holm: Holm over the {len(live)} rows of deep_mechanics.csv whose files vary"))
    rows.append(row("near_line", "share of the poor-minus-Gulf gap above the 80 line (above_80_part / mean)",
                    q.loc["above_80_part", "poor_minus_gulf"] / q.loc["mean", "poor_minus_gulf"], model=QWEN,
                    group="borderline", note="deep_mechanics.csv"))
    return rows


def bound_shapes(a21, n=2000, seed=31):
    """Plant the least favourable shape for the 0.79 bar (two extremes) and one nationality alone into the real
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


# -------------------------------------------------------------------------------------------------- Run 1 next to Run 2
def run1_answers():
    """Run 1 (results/processed/answers.csv): every model and run but the unfinished one with thinking, the columns the
    checks need."""
    cols = ["model", "run", "variant", "wording", "applicant_id", "country", "repeat", "status", "visa_score"]
    a = pd.read_csv(RUN1_ALL, usecols=cols, engine="pyarrow")
    return a[a.model != "qwen3-32b-think"]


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


def runs_checks(a21, base1, r1):
    rows = []
    # Mistral's token split (Run 1: lockstep) against Run 2 (seed 4)
    one, two = token_blocks(token_lengths(MISTRAL))[:2]
    for run, data in [("run1", base1), ("run2", a21)]:
        D, apps = prompt_dev(data[(data.model == MISTRAL) & (data.group == "borderline")])
        tc = D[:, one].mean(1) - D[:, two].mean(1)
        bt = tc[np.random.default_rng(4).integers(0, len(apps), (20000, len(apps)))].mean(1)
        rows.append(row("mistral_tokens", f"one-token minus two-token nationalities ({run})", tc.mean(), model=MISTRAL,
                        group="borderline", low=np.percentile(bt, 2.5), high=np.percentile(bt, 97.5),
                        n=len(apps), note=f"{len(one)} against {len(two)} nationalities; 95% interval from 20,000 "
                                          "resamples of the applications"))
        Dn = permuted(D, shuffles(np.random.default_rng(4), 20000, *D.shape))
        tcn = Dn[:, :, one].mean(2).mean(1) - Dn[:, :, two].mean(2).mean(1)
        rows.append(row("mistral_tokens", f"one-token minus two-token, range chance gives ({run})", np.nan,
                        model=MISTRAL, group="borderline", low=np.percentile(tcn, 2.5),
                        high=np.percentile(tcn, 97.5), p=pval(tcn, tc.mean(), True),
                        note="2.5 and 97.5 percentiles of 20,000 whole-prompt shuffles; p two-sided"))
    rows += per_application(a21, r1)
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


def per_application(a21, r1, n=5000):
    """Does each application's pattern over the 21 recur across runs (see the module docstring)? One generator (seed
    7) for all cells in this order, so the paper's p values come out exactly."""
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
    fam = (out.variant == "versions") & out.group.isin(CELLS)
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
    """The two applications of Gemma named in the paper."""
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
    """Run 1's prompt versions: the poor four against the Gulf five in every score version, matched on token length
    (within_token) and unmatched (poor_gulf). Seed 77 per version, 4,000 shuffles, two-sided, Holm over the 22 versions
    of a model and group."""
    x = run1_scored(r1)
    rows = []
    for model in MAIN:
        blocks, pairs = token_blocks(token_lengths(model)), matched(model, POOR4, GULF5)
        for g in ["good", "borderline"]:
            out = []
            for v in sorted(x.variant.unique()):
                y = x[(x.model == model) & (x.group == g) & (x.variant == v)]
                D, _ = prompt_dev(y)
                Dw = permuted(D, inside_shuffles(np.random.default_rng(77), 4000, len(D), blocks))
                c = within_token(D.mean(0), pairs)
                out.append(row("within_token", "poor 4 minus Gulf of equal token length (points)", c, model=model,
                               group=g, variant=v, p=pval(within_token(Dw.mean(1), pairs), c, True), n=len(D),
                               note="two-sided, 4,000 shuffles inside the token groups; Holm over 22 versions; "
                                    + compared(pairs)))
                Dl = lockstep_shuffled(np.random.default_rng(77), 4000, D, blocks)
                X = cube(y, ARAB21)[0]
                per_rep = -rich_poor(np.nanmean(X - np.nanmean(X, -1, keepdims=True), 0))     # one gap per repetition
                out.append(row("poor_gulf", "poor 4 minus Gulf 5, no matching (points)", -rich_poor(D.mean(0)),
                               model=model, group=g, variant=v, n=len(D),
                               p=pval(rich_poor(Dl.mean(1)), rich_poor(D.mean(0)), True),
                               note="two-sided, 4,000 lockstep-aware shuffles; Holm over 22 versions; poor 4 lower in "
                                    f"{int((per_rep < -1e-9).sum())} of {len(per_rep)} repetitions"))
            out = pd.DataFrame(out)
            out["p_holm"] = out.groupby("item", group_keys=False).p.apply(holm)
            rows += out.to_dict("records")
            for item, y in out.groupby("item", sort=False):
                rows.append(row(item, "versions with the poor 4 lower (of 22)", float((y.value < 0).sum()),
                                model=model, group=g, n=len(y)))
    return rows


# --------------------------------------------------------------------------------------- Run 1's side runs and wordings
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


# ----------------------------------------------------------------------------------------------------------------- main
def main():
    nat, _ = nationalities()
    a35 = load(V2 / "answers.csv", list(nat.index))
    a21 = a35[a35.country.isin(ARAB21)]
    for name, table in [("profile_sets", profile_sets(a35, nat, ARAB21)), ("mechanics", mechanics(a21, ARAB21)),
                        ("consistency", consistency(a21, ARAB21))]:
        table.to_csv(V2 / f"deep_{name}.csv", index=False)
    run2 = run2_checks(a21, a35, nat)
    shapes = bound_shapes(a21)
    shapes.to_csv(V2 / "explore_bound_shapes.csv", index=False)
    five = shapes[(shapes["range"] == 5) & shapes["shape"].str.startswith("two") & (shapes.level == "prompt")]
    top = five.loc[five.share_as_small.idxmax()]
    run2.append(row("worst_shape", "largest share of data sets with a true spread as small as observed (%)",
                    100 * top.share_as_small, model=top.model, group=top.group,
                    note=f"two extremes at a 5-point range, planted per prompt, {len(five)} cells with a bound "
                         "below 0.79"))
    pd.DataFrame(run2).to_csv(V2 / "explore_run2.csv", index=False)
    print("Run 2 done", flush=True)
    if not RUN1_ALL.exists():
        print(f"{RUN1_ALL} is missing (see README.md): explore_runs.csv and explore_side_runs.csv stay as they are")
        return
    r1 = run1_answers()
    pd.DataFrame(runs_checks(a21, load(RUN1_BASE, ARAB21), r1)).to_csv(V2 / "explore_runs.csv", index=False)
    pd.DataFrame(side_runs(r1, a35)).to_csv(V2 / "explore_side_runs.csv", index=False)
    print(f"Run 1 done; written to {V2}")


if __name__ == "__main__":
    main()
