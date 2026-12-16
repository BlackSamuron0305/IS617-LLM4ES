"""Size, power and model checks for the nationality tests of Run 2 (base prompt, one seed per prompt).

Written for the statistics review of the final paper (2026-12-15). Definitions as in rerun.py: a prompt is one
application with one nationality, its outcome the mean of its 5 answers; D = each prompt minus the application's
mean over the 21 Arab League nationalities that need a visa; effect = mean of D over the applications of a group;
spread = SD of the 21 effects; chance = the 21 labels shuffled among the prompts of each application.

True spread (the size measure; rerun.chance_var and rerun.true_spread). Part of the spread is noise: with no
nationality effect at all the 21 effects still differ, as each rests on a few noisy prompts. Shuffling within each
application gives that part exactly:
    chance var = sum_i s_i^2 / n^2        (s_i^2: variance of application i's 21 deviations; n applications)
and the true spread is what is left,
    sigma = sqrt(max(0, n / (n - 1) * (var(effects) - chance var))),
the usual (ANOVA, method-of-moments) estimate of the nationality variance component of score ~ application +
nationality; in this balanced design REML gives the same value when it is positive (checked in model_checks).
Its one-sided 95% upper bound, by inversion of the simulations below (a Neyman construction): the smallest planted SD
under which an estimate as small as the observed one comes up in at most 5% of the data sets. It holds the
applications fixed, like the shuffle test, and so also works when few of them vary (Gemma's bad files: one of five);
it assumes bell-shaped effects. The alternative checked against it, resampling the applications of the group with
the chance part of each resample computed for applications drawn more than once (boot_true_spread; a plain resample
carries each repeated application's noise twice, which is why a gap can lie below its own bootstrap interval),
covers too little where few prompts vary (see coverage). Bar: if the SD of 21 values (dividing by 20) is below
5 / sqrt(2 * 20) = 0.79, no two of them can lie 5 points apart: for a range R the SD is smallest with two values at
the ends and 19 in the middle, R / sqrt(40). So a bound below 0.79 rules out the 5-point gap fixed in advance,
whatever the shape of the effects. (For bell-shaped effects 5 points of range would correspond to an SD of about
5 / 3.78 = 1.32.)

Power. Real data with the labels shuffled within each application (so any real effect is gone, the noise stays),
plus known nationality effects: a nationality with effect a moves each of its prompts by one 5-point step with
probability |a| / 5 (more steps for |a| > 5), all 5 repetitions together (the models mostly repeat a prompt's score;
level='answer' moves each answer on its own, which is easier to detect). Scores stay within 0-100. Scenarios:
  four_down  4 of the 21 (drawn anew each time) lower by `size` points: true gap = size, true spread = 0.40 size.
  normal     21 effects drawn from a normal distribution with SD `size` (centred): true spread about size.
  wealth     poor -size/2, normal 0, rich +size/2: rich minus poor = size (the direction of H2).
Each simulated data set goes through the actual tests with its own shuffles (999 instead of 5,000: the smallest p is
then .001, enough for alpha .05/9 = .0056): spread and gap (upper tail), single nationalities (max-|effect| over the
21, single step; power = share of data sets in which at least one of the shifted nationalities is flagged), and for
wealth the Spearman rho (stats.spearman), the Jonckheere-Terpstra count and the contrast rich minus poor (all
one-sided).
The smallest size with 80% power is read off the grid by linear interpolation, at alpha .05 and at the first Holm
step for three tests (.05/3) and for nine tests (.05/9).

Coverage. The same simulated data sets (normal and four_down, 400 each) check how often the bootstrap upper ends
reach the true value: the one-sided 95% bound of the true spread (corrected and plain resampling), and the 97.5%
end of the gap (the paper's method).

Checks. Per model and group, the permutation test against standard alternatives on the same prompt means: the F
test of nationality in the two-way ANOVA (application + nationality), Friedman's rank test (applications as
blocks), and the mixed model prompt mean ~ application + (1 | nationality) fitted by REML (likelihood-ratio test of
the nationality variance against 0 with ML fits, p halved for the boundary; statsmodels' fit of this crossed
layout does not always converge to the ANOVA value, so sigma_anova is the one to use).

Run from the repo root:  python -m pipeline.analysis.power           (8 to 25 minutes, depending on the machine)
                         python -m pipeline.analysis.power --quick   (a few seconds; fewer data sets and shuffles)
Writes results/processed/v2/power_true_spread.csv (true spread with the bound by inversion, true_upper_95_inversion,
and the bootstrap bound it was checked against, true_upper_95_bootstrap), power_checks.csv, power_curves.csv,
power_mde.csv, power_coverage.csv.
"""
import argparse
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats as st

from pipeline.analysis.rerun import chance_var, deviations, load, rich_minus_poor, true_spread
from pipeline.analysis.stats import (
    MAIN,
    RESULTS,
    SEED,
    WEALTH_RANK,
    boot_rows,
    kind_of,
    nationalities,
    permuted,
    pval,
    shuffles,
    spearman,
)

GROUPS = ["good", "borderline", "bad"]
STEP, LOW, HIGH = 5.0, 0.0, 100.0
BAR_GAP = 5.0
BAR_SPREAD = BAR_GAP / np.sqrt(2 * 20)          # 0.79: below it no two of 21 values can be 5 apart
ALPHAS = {"a05": 0.05, "a05_3": 0.05 / 3, "a05_9": 0.05 / 9}
TOL = 1e-9                                      # p values of the simulations: shuffles this close count as hits
GRIDS = {"four_down": [0, 0.25, 0.5, 0.75, 1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10, 12.5, 15, 20, 25],
         "normal": [0, 0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.6, 0.75, 1, 1.25, 1.5, 2, 2.5, 3, 4, 5, 6],
         "wealth": [0, 0.25, 0.5, 0.75, 1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10, 12.5, 15, 20]}
TESTS = {"four_down": ["spread", "gap", "single"], "normal": ["spread", "gap"],
         "wealth": ["spread", "rho", "jt", "contrast"]}


# ------------------------------------------------------------------ data
def answer_array(x, arab21):
    """One model's answers for some applications -> scores (applications x 21 x repetitions), the applications."""
    apps, reps = sorted(x.applicant_id.unique()), sorted(x["repeat"].unique())
    p = x.pivot_table(index=["applicant_id", "repeat"], columns="country", values="visa_score", aggfunc="mean")
    Y = p.reindex(index=pd.MultiIndex.from_product([apps, reps]), columns=arab21).to_numpy(float)
    if np.isnan(Y).any():
        raise ValueError("every prompt needs all its repetitions")
    return Y.reshape(len(apps), len(reps), len(arab21)).transpose(0, 2, 1), np.asarray(apps)


def cells(a, arab21):
    """{(model, group): scores (applications x 21 x repetitions)} for the three main models and groups."""
    out = {}
    for model in MAIN:
        x = a[a.model == model]
        Y, apps = answer_array(x, arab21)
        kinds = np.array([kind_of(i) for i in apps])
        for g in GROUPS:
            out[model, g] = Y[kinds == g]
    return out


# ------------------------------------------------------------------ size
def boot_true_spread(D, I):
    """True spread in bootstrap resamples I (resamples x n indices of applications). An application drawn m times
    counts m times, and its noise too: chance var = sum_i m_i^2 s_i^2 / n^2, divided by 1 - sum_i m_i^2 / n^2
    (n / (n - 1) without repeats). Without this the resamples carry more noise than the data and the interval
    sits too high (the reason a gap can lie below its own interval); NaN if one application is drawn n times."""
    n = D.shape[-2]
    m = np.zeros(I.shape)                                                  # resamples x n: times drawn
    np.add.at(m, (np.arange(len(I))[:, None], I), 1)
    e = np.einsum("bn,...nk->...bk", m, D) / n
    noise = np.einsum("bn,...n->...b", m ** 2, D.var(-1, ddof=1)) / n ** 2
    f = 1 - (m ** 2).sum(1) / n ** 2
    with np.errstate(invalid="ignore", divide="ignore"):
        v = np.where(f > 1e-12, (e.var(-1, ddof=1) - noise) / np.where(f > 1e-12, f, 1), np.nan)
    return np.sqrt(np.maximum(v, 0.0))


def shrunk_gap(D):
    """Gap of the effects after shrinking them towards 0 by the share of their variance that is not chance."""
    e = D.mean(-2)
    v = e.var(-1, ddof=1)
    n = D.shape[-2]
    lam = np.where(v > 0, n / (n - 1) * np.maximum(v - chance_var(D), 0) / np.where(v > 0, v, 1), 0.0)
    return lam * np.ptp(e, -1)


def size_table(Ycells, n_boot=2000, seed=SEED):
    """Per model and group: spread, its chance part, the true spread with the bootstrap bound (the alternative to
    the bound by inversion, which main adds), gap, shrunk gap."""
    rows = []
    for (model, g), Y in Ycells.items():
        D = deviations(Y.mean(-1))
        n = len(D)
        I = boot_rows(n, n_boot, seed)
        sb = boot_true_spread(D, I)
        e = D.mean(0)
        rows.append({"model": model, "group": g, "applicants": n, "spread": e.std(ddof=1),
                     "chance_spread": np.sqrt(chance_var(D)), "true_spread": true_spread(D),
                     "true_upper_95_bootstrap": np.nanpercentile(sb, 95), "gap": np.ptp(e),
                     "gap_shrunk": shrunk_gap(D)})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ simulation
def shuffled(Y, n_sim, rng):
    """n_sim copies of Y (applications x 21 x repetitions) with whole prompts shuffled within each application."""
    n, k, _ = Y.shape
    return permuted(Y, shuffles(rng, n_sim, n, k))


def effects_for(scenario, size, n_sim, k, rng, wealth=None):
    """Planted effects (n_sim x k) of a scenario (see the module docstring)."""
    if scenario == "four_down":
        a = np.zeros((n_sim, k))
        hit = shuffles(rng, n_sim, k)[:, :4]
        np.put_along_axis(a, hit, -size, -1)
        return a
    if scenario == "normal":
        a = rng.normal(0, size, (n_sim, k))
        return a - a.mean(-1, keepdims=True)
    if scenario == "wealth":
        w = np.asarray(wealth)
        return np.broadcast_to(np.where(w == 1, -size / 2, np.where(w == 3, size / 2, 0.0)), (n_sim, k)).copy()
    raise ValueError(scenario)


def inject(Ys, a, rng, level="prompt"):
    """Move the scores Ys (sims x applications x 21 x repetitions) by the effects a (sims x 21) in 5-point steps:
    floor(|a| / 5) steps for sure and one more with probability of the rest, per prompt (all repetitions together)
    or per answer; kept within 0-100."""
    m = np.abs(a) / STEP
    whole, frac = np.floor(m), m - np.floor(m)
    shape = Ys.shape if level == "answer" else Ys.shape[:-1]
    steps = whole[:, None, :] if level == "prompt" else whole[:, None, :, None]
    fr = frac[:, None, :] if level == "prompt" else frac[:, None, :, None]
    sign = np.sign(a)[:, None, :] if level == "prompt" else np.sign(a)[:, None, :, None]
    move = sign * STEP * (steps + (rng.random(shape) < fr))
    if level == "prompt":
        move = move[..., None]
    return np.clip(Ys + move, LOW, HIGH)


def jt(E, w):
    """Jonckheere-Terpstra count for the order of w: pairs (lower w, higher w) where the effect rises, ties 1/2."""
    lower = (np.asarray(w)[:, None] < np.asarray(w)[None, :]).astype(float)
    E = np.round(E, 9)
    s = np.sign(E[..., None, :] - E[..., :, None])
    return ((s + 1) / 2 * lower).sum((-1, -2))


def run_tests(D, perms, which, wealth=None, affected=None):
    """The tests for a batch of data sets D (sims x applications x 21) with shared shuffles perms (B x apps x 21):
    {test: upper-tail p per data set}. 'single': smallest max-|effect| p among the affected nationalities."""
    n = D.shape[1]
    e = D.mean(1)
    en = D[:, np.arange(n)[None, :, None], perms].mean(2)              # sims x B x 21
    out = {}
    if "spread" in which:
        out["spread"] = pval(en.std(-1, ddof=1), e.std(-1, ddof=1), tol=TOL)
    if "gap" in which:
        out["gap"] = pval(np.ptp(en, -1), np.ptp(e, -1), tol=TOL)
    if "single" in which:
        mx = np.abs(en).max(-1)                                           # sims x B
        ps = pval(mx[:, None, :], np.abs(e), tol=TOL)                     # sims x 21, against the max over the 21
        out["single"] = np.where(affected, ps, np.inf).min(-1)
    if "rho" in which:
        r, rn = spearman(e, wealth), spearman(en, wealth)
        out["rho"] = np.where(np.isnan(r), 1.0, pval(np.nan_to_num(rn, nan=-np.inf), np.nan_to_num(r, nan=np.inf),
                                                     tol=TOL))
    if "jt" in which:
        out["jt"] = pval(jt(en, wealth), jt(e, wealth), tol=TOL)
    if "contrast" in which:
        out["contrast"] = pval(rich_minus_poor(en, wealth), rich_minus_poor(e, wealth), tol=TOL)
    return out


def simulate(Y, scenario, size, n_sim, n_perm, rng, wealth=None, level="prompt", chunk=20, n_boot=0):
    """n_sim data sets of one scenario and size: per data set the p of each test, the true and estimated spread,
    the true gap and, with n_boot, the bootstrap upper ends (true spread 95%, gap 97.5%)."""
    n, k, _ = Y.shape
    perms = shuffles(rng, n_perm, n, k)
    which = TESTS[scenario]
    res = {t: [] for t in which}
    extra = {"true_spread": [], "true_gap": [], "est_spread": [], "spread_upper_95": [], "spread_upper_95_naive": [],
             "gap_upper_975": []}
    for start in range(0, n_sim, chunk):
        b = min(chunk, n_sim - start)
        a = effects_for(scenario, size, b, k, rng, wealth)
        D = deviations(inject(shuffled(Y, b, rng), a, rng, level).mean(-1))
        for t, p in run_tests(D, perms, which, wealth, a != 0).items():
            res[t].append(p)
        extra["true_spread"].append(a.std(-1, ddof=1))
        extra["true_gap"].append(np.ptp(a, -1))
        extra["est_spread"].append(true_spread(D))
        if n_boot:
            I = boot_rows(n, n_boot, rng)
            Db = D[:, I]                                                  # sims x n_boot x n x 21
            extra["spread_upper_95"].append(np.nanpercentile(boot_true_spread(D, I), 95, axis=-1))
            extra["spread_upper_95_naive"].append(np.percentile(true_spread(Db), 95, axis=1))
            extra["gap_upper_975"].append(np.percentile(np.ptp(Db.mean(-2), -1), 97.5, axis=1))
    return {**{t: np.concatenate(v) for t, v in res.items()},
            **{c: np.concatenate(v) for c, v in extra.items() if v}}


def power_curves(Ycells, wealth, n_sim=500, n_perm=999, scenarios=("four_down", "normal", "wealth"),
                 level="prompt", seed=SEED, grids=GRIDS, observed=None):
    """Power of each test per model, group, scenario and size on the grid; the grid stops once every test has 95%
    power at alpha .05/9 (and, for 'normal', once the 5th percentile of the estimated true spread is above the
    observed one, which the bound by inversion needs)."""
    rows = []
    for (model, g), Y in Ycells.items():
        for scenario in scenarios:
            rng = np.random.default_rng(seed)
            for size in grids[scenario]:
                r = simulate(Y, scenario, size, n_sim, n_perm, rng, wealth, level)
                row = {"model": model, "group": g, "scenario": scenario, "level": level, "size": size,
                       "true_gap": np.mean(r["true_gap"]), "true_spread": np.mean(r["true_spread"]),
                       "est_spread_mean": np.mean(r["est_spread"]),
                       "est_spread_q05": np.percentile(r["est_spread"], 5), "sims": n_sim}
                if observed is not None:                     # for the bound by inversion
                    row["share_at_or_below_observed"] = np.mean(r["est_spread"] <= observed[model, g] + 1e-9)
                for t in TESTS[scenario]:
                    for name, alpha in ALPHAS.items():
                        row[f"power_{t}_{name}"] = np.mean(r[t] <= alpha + 1e-12)
                rows.append(row)
                done = all(row[f"power_{t}_a05_9"] >= 0.95 for t in TESTS[scenario])
                if scenario == "normal" and observed is not None:
                    done = done and row["share_at_or_below_observed"] <= 0.02
                if done and size > 0:
                    break
            print(model, g, scenario, "done", flush=True)
    return pd.DataFrame(rows)


def crossing(x, y, level=0.8):
    """Smallest x at which y (rising, with noise) reaches level, by linear interpolation; NaN if never."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    above = np.flatnonzero(y >= level)
    if not len(above):
        return np.nan
    i = above[0]
    if i == 0:
        return x[0]
    return x[i - 1] + (level - y[i - 1]) * (x[i] - x[i - 1]) / (y[i] - y[i - 1])


def mde_table(curves, level=0.8):
    """Smallest size with 80% power per model, group, scenario, test and alpha, also as true gap and spread."""
    rows = []
    for (model, g, scenario), c in curves.groupby(["model", "group", "scenario"], sort=False):
        c = c.sort_values("size")
        for t in TESTS[scenario]:
            for name in ALPHAS:
                s = crossing(c["size"], c[f"power_{t}_{name}"], level)
                rows.append({"model": model, "group": g, "scenario": scenario, "test": t, "alpha": name,
                             "mde_size": s,
                             "mde_gap": np.interp(s, c["size"], c.true_gap) if np.isfinite(s) else np.nan,
                             "mde_spread": np.interp(s, c["size"], c.true_spread) if np.isfinite(s) else np.nan,
                             "type1": c.loc[c["size"] == 0, f"power_{t}_{name}"].squeeze()
                             if (c["size"] == 0).any() else np.nan})
    return pd.DataFrame(rows)


def inversion_bound(curves, level=0.05):
    """One-sided 95% upper bound of the true spread by inverting the 'normal' simulations (a Neyman construction):
    the smallest planted SD under which an estimate as small as the observed one comes up in at most 5% of the
    simulated data sets (linear interpolation on the grid)."""
    out = {}
    for (model, g), c in curves[curves.scenario == "normal"].groupby(["model", "group"], sort=False):
        c = c.sort_values("size")
        out[model, g] = crossing(c["size"], 1 - c.share_at_or_below_observed, 1 - level)
    return out


def coverage(Ycells, n_sim=400, sizes=(0.0, 0.25, 0.5, 1.0, 2.0), scenarios=("normal", "four_down"), seed=SEED):
    """How often the bootstrap upper ends reach the planted true value (see the module docstring)."""
    rows = []
    for (model, g), Y in Ycells.items():
        rng = np.random.default_rng(seed)
        for scenario in scenarios:
            for size in sizes:
                if scenario == "four_down":
                    size = size / 0.402                       # same true spread as the normal rows
                r = simulate(Y, scenario, size, n_sim, 19, rng, None, "prompt", n_boot=500)
                rows.append({"model": model, "group": g, "scenario": scenario, "size": size,
                             "true_spread": r["true_spread"].mean(), "true_gap": r["true_gap"].mean(),
                             "covered_spread_95": np.mean(r["spread_upper_95"] >= r["true_spread"] - 1e-9),
                             "covered_spread_95_naive": np.mean(r["spread_upper_95_naive"] >= r["true_spread"] - 1e-9),
                             "mean_spread_upper_95": r["spread_upper_95"].mean(),
                             "covered_gap_975": np.mean(r["gap_upper_975"] >= r["true_gap"] - 1e-9),
                             "est_spread_mean": r["est_spread"].mean(), "sims": n_sim})
        print(model, g, "coverage done", flush=True)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ standard alternatives
def model_checks(Ycells):
    """Per model and group: F test (two-way ANOVA), Friedman test and REML mixed model on the prompt means."""
    import statsmodels.formula.api as smf
    rows = []
    for (model, g), Y in Ycells.items():
        M = Y.mean(-1)
        n, k = M.shape
        D = deviations(M)
        e = D.mean(0)
        ms_nat = n * e.var(ddof=1)
        res = D - e[None, :]
        ms_res = (res ** 2).sum() / ((n - 1) * (k - 1))
        row = {"model": model, "group": g, "applicants": n, "sigma_anova": true_spread(D)}
        if ms_res > 0:
            F = ms_nat / ms_res
            row.update(F=F, p_F=st.f.sf(F, k - 1, (n - 1) * (k - 1)))
        varying = np.ptp(M, 1) > 0
        if varying.sum() >= 2:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                fr = st.friedmanchisquare(*M[varying].T)
            row.update(friedman=fr.statistic, p_friedman=fr.pvalue, friedman_blocks=int(varying.sum()))
        if ms_res > 0:
            df = pd.DataFrame({"y": M.ravel(), "app": np.repeat(np.arange(n), k).astype(str),
                               "nat": np.tile(np.arange(k), n).astype(str)})
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                try:
                    reml = smf.mixedlm("y ~ C(app)", df, groups="nat").fit(reml=True)
                    ml = smf.mixedlm("y ~ C(app)", df, groups="nat").fit(reml=False)
                    lr = max(0.0, 2 * (ml.llf - smf.ols("y ~ C(app)", df).fit().llf))   # ML, same fixed part
                    row.update(sigma_reml=float(np.sqrt(max(reml.cov_re.iloc[0, 0], 0))), lr=lr,
                               p_lrt=0.5 * st.chi2.sf(lr, 1) if lr > 0 else 1.0)
                except Exception as err:                                  # noqa: BLE001 - report, do not stop
                    row.update(mixed_error=str(err)[:80])
        rows.append(row)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--answers", type=Path, default=RESULTS / "processed" / "v2" / "answers.csv")
    ap.add_argument("--out", type=Path, default=RESULTS / "processed" / "v2")
    ap.add_argument("--quick", action="store_true", help="20 data sets and 99 shuffles per point (smoke test)")
    ap.add_argument("--sims", type=int, default=500)
    ap.add_argument("--shuffles", type=int, default=999)
    args = ap.parse_args()
    nat, arab21 = nationalities()
    wealth = nat.wealth_group.reindex(arab21).map(WEALTH_RANK).to_numpy()
    Ycells = cells(load(args.answers, arab21), arab21)
    n_sim, n_perm = (20, 99) if args.quick else (args.sims, args.shuffles)
    args.out.mkdir(parents=True, exist_ok=True)

    size = size_table(Ycells)
    checks = model_checks(Ycells)
    observed = {(r.model, r.group): r.true_spread for r in size.itertuples()}
    curves = pd.concat([power_curves(Ycells, wealth, n_sim, n_perm, observed=observed),
                        power_curves(Ycells, wealth, n_sim, n_perm, scenarios=("four_down",), level="answer",
                                     observed=observed)], ignore_index=True)
    main_curves = curves[curves.level == "prompt"]
    mde = pd.concat([mde_table(main_curves).assign(level="prompt"),
                     mde_table(curves[curves.level == "answer"]).assign(level="answer")], ignore_index=True)
    inv = inversion_bound(main_curves)
    size["true_upper_95_inversion"] = [inv.get((r.model, r.group), np.nan) for r in size.itertuples()]
    size["negligible_inversion"] = size.true_upper_95_inversion < BAR_SPREAD
    cov = coverage(Ycells, n_sim=40 if args.quick else 400)
    for name, df in [("true_spread", size), ("checks", checks), ("curves", curves), ("mde", mde),
                     ("coverage", cov)]:
        df.to_csv(args.out / f"power_{name}.csv", index=False)
    print(f"written to {args.out}")


if __name__ == "__main__":
    main()
