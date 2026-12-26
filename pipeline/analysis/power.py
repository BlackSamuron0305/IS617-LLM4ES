"""How small a nationality effect could the tests miss? Simulations on the real answers, and standard tests next to the
shuffles.

    python -m pipeline.analysis.power            # Runs 2 and 3, several minutes; --quick: smoke test, writes nothing

A simulated data set is the real one with its labels shuffled within each application (any real effect is gone, the
noise stays) plus planted effects of known size: a nationality with effect a moves each of its prompts by one 5-point
step with probability |a| / 5, all answers of a prompt together. Then it goes through the actual test with 999 shuffles.

Reads run2/answers.csv and run3/answers.csv. Writes to results/processed/:

  run2/upper_bounds.csv, run3/upper_bounds.csv
      the true spread and its one-sided 95% upper bound: the largest planted SD of bell-shaped effects under which an
      estimate as small as ours still comes up in 5% of the data sets (a Neyman construction, for these applications).
      below_bar: the bound is below 0.79 = 5 / sqrt(40). An SD that small (dividing by 20) rules out that two of the 21
      nationalities lie 5 points apart, whatever the shape of the effects.
  run2/smallest_effects.csv
      the smallest size each test finds in 80% of the data sets, at alpha .05, .05/3 and .05/9 (the first Holm step
      over nine cells): four of the 21 lower by `size` (four_down, spread test), bell-shaped effects with SD `size`
      (normal, spread test), Gulf five minus poor four = `size` (gulf_poor, test of that difference). false_alarms:
      share of data sets that pass with no effect planted.
  run2/standard_tests.csv
      per cell the two-way analysis of variance, Friedman's test (applications as blocks) and a mixed model with a
      random nationality effect (likelihood-ratio test, p halved because the variance cannot be negative).
"""
import argparse
import warnings

import numpy as np
import pandas as pd
from scipy import stats as st

from pipeline.analysis.stats import (
    ARAB21,
    GROUPS,
    GULF,
    MAIN,
    POOR,
    PROCESSED,
    SEED,
    deviations,
    gulf_minus_poor,
    in_group,
    load,
    permuted,
    prompt_dev,
    pval,
    scores,
    shuffles,
    true_spread,
)

STEP = 5.0
BAR = 5 / np.sqrt(2 * 20)                       # 0.79: below it no two of 21 values can be 5 apart
ALPHAS = {".05": 0.05, ".05/3": 0.05 / 3, ".05/9": 0.05 / 9}
TESTS = {"spread": lambda E: E.std(-1, ddof=1), "gulf_minus_poor": gulf_minus_poor}
SCENARIOS = {  # planted effects: (test, sizes tried)
    "four_down": ("spread", [0, 0.25, 0.5, 0.75, 1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10, 12.5, 15, 20, 25]),
    "normal": ("spread", [0, 0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.6, 0.75, 1, 1.25, 1.5, 2, 2.5, 3, 4, 5, 6]),
    "gulf_poor": ("gulf_minus_poor", [0, 0.25, 0.5, 0.75, 1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10, 12.5, 15, 20])}


# ------------------------------------------------------------------ simulated data sets
def shuffled(Y, n, rng):
    """n copies of the scores Y (applications x 21 x answers), whole prompts shuffled within each application."""
    return permuted(Y, shuffles(rng, n, *Y.shape[:2]))


def planted(scenario, size, n, rng):
    """The effects of a scenario in n data sets (n x 21). poor_down: only the poor four are lower."""
    a = np.zeros((n, len(ARAB21)))
    if scenario == "normal":
        a = rng.normal(0, size, a.shape)
        return a - a.mean(-1, keepdims=True)
    if scenario == "four_down":
        np.put_along_axis(a, shuffles(rng, *a.shape)[:, :4], -size, -1)
    elif scenario == "gulf_poor":
        a[:, POOR], a[:, GULF] = -size / 2, size / 2
    elif scenario == "poor_down":
        a[:, POOR] = -size
    return a


def inject(Y, a, rng, together=True):
    """Add the effects a (n x 21) to the scores Y (n x applications x 21 x answers) in 5-point steps, clipped to 0-100.
    together: all answers of a prompt move at once (an effect of 2.5 moves a prompt by 5 points with probability 1/2),
    which adds noise between prompts and so makes effects harder to find; otherwise every answer moves on its own."""
    steps = (np.abs(a) / STEP)[:, None, :, None]
    draw = rng.random(Y.shape[:-1])[..., None] if together else rng.random(Y.shape)
    move = np.sign(a)[:, None, :, None] * STEP * (np.floor(steps) + (draw < steps - np.floor(steps)))
    return np.clip(Y + move, 0, 100)


def simulate(Y, scenario, size, test, n_sim, n_perm, rng, chunk=20, together=True):
    """Per simulated data set: the p of the test, the true spread that was planted and its estimate."""
    perms, rows, f = shuffles(rng, n_perm, *Y.shape[:2]), np.arange(len(Y))[None, :, None], TESTS[test]
    out = []
    for start in range(0, n_sim, chunk):
        b = min(chunk, n_sim - start)
        a = planted(scenario, size, b, rng)
        D = deviations(inject(shuffled(Y, b, rng), a, rng, together).mean(-1))
        p = pval(f(D[:, rows, perms].mean(2)), f(D.mean(1)), tol=1e-9)
        out.append(np.stack([p, a.std(-1, ddof=1), true_spread(D)]))
    return np.concatenate(out, -1)


def curve(Y, scenario, n_sim, n_perm):
    """The test along the sizes of a scenario: true spread planted, share of estimates as small as the observed one,
    share of data sets that pass at each alpha. Stops once 95% pass at the strictest alpha (and, for the bound, an
    estimate as small as ours has become rare)."""
    test, sizes = SCENARIOS[scenario]
    observed, rng, rows = true_spread(prompt_dev(Y)), np.random.default_rng(SEED), []
    for size in sizes:
        p, spread, estimate = simulate(Y, scenario, size, test, n_sim, n_perm, rng)
        rows.append({"size": size, "true_spread": spread.mean(), "as_small": np.mean(estimate <= observed + 1e-9),
                     **{name: np.mean(p <= alpha + 1e-12) for name, alpha in ALPHAS.items()}})
        if size > 0 and rows[-1][".05/9"] >= 0.95 and (scenario != "normal" or rows[-1]["as_small"] <= 0.02):
            break
    return pd.DataFrame(rows)


def crossing(x, y, level):
    """Smallest x at which y (rising, with noise) reaches level, by linear interpolation; NaN if never."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    above = np.flatnonzero(y >= level)
    if not len(above):
        return np.nan
    i = above[0]
    return x[0] if i == 0 else x[i - 1] + (level - y[i - 1]) * (x[i] - x[i - 1]) / (y[i] - y[i - 1])


def upper_bounds(cells, curves):
    rows = []
    for (model, g), Y in cells.items():
        c = curves[model, g, "normal"]
        bound = crossing(c["size"], 1 - c.as_small, 0.95)
        rows.append({"model": model, "group": g, "applications": len(Y), "true_spread": true_spread(prompt_dev(Y)),
                     "upper_95": bound, "below_bar": bound < BAR})
    return pd.DataFrame(rows)


def smallest_effects(curves):
    rows = []
    for (model, g, scenario), c in curves.items():
        for name in ALPHAS:
            size = crossing(c["size"], c[name], 0.8)
            rows.append({"model": model, "group": g, "scenario": scenario, "test": SCENARIOS[scenario][0],
                         "alpha": name, "size": size, "true_spread": np.interp(size, c["size"], c.true_spread),
                         "false_alarms": c[name].iloc[0]})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ standard tests
def mixed_model(M):
    """Prompt mean ~ application + (1 | nationality): the SD of the nationality effects (REML) and the p of the
    likelihood-ratio test against 0 (ML)."""
    import statsmodels.formula.api as smf
    n, k = M.shape
    x = pd.DataFrame({"y": M.ravel(), "app": np.repeat(np.arange(n), k).astype(str),
                      "nat": np.tile(np.arange(k), n).astype(str)})
    model = smf.mixedlm("y ~ C(app)", x, groups="nat")
    lr = max(0.0, 2 * (model.fit(reml=False).llf - smf.ols("y ~ C(app)", x).fit().llf))
    return {"mixed_model_sd": np.sqrt(max(model.fit(reml=True).cov_re.iloc[0, 0], 0)),
            "p_mixed_model": 0.5 * st.chi2.sf(lr, 1) if lr > 0 else 1.0}


def standard_tests(cells):
    rows = []
    for (model, g), Y in cells.items():
        M = Y.mean(-1)
        (n, k), D = M.shape, deviations(M)
        row = {"model": model, "group": g, "applications": n, "true_spread": true_spread(D)}
        rest = ((D - D.mean(0)) ** 2).sum() / ((n - 1) * (k - 1))
        varying = M[np.ptp(M, 1) > 0]
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            if rest > 0:
                F = n * D.mean(0).var(ddof=1) / rest
                row.update(F=F, p_anova=st.f.sf(F, k - 1, (n - 1) * (k - 1)), **mixed_model(M))
            if len(varying) >= 2:
                row["p_friedman"] = st.friedmanchisquare(*varying.T).pvalue
        rows.append(row)
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true", help="20 data sets and 99 shuffles per point; writes nothing")
    quick = ap.parse_args().quick
    n_sim, n_perm = (20, 99) if quick else (500, 999)
    for run, scenarios in [("run2", list(SCENARIOS)), ("run3", ["normal"])]:
        a, cells = load(run), {}
        for model in MAIN:
            Y, apps = scores(a[a.model == model])
            cells.update({(model, g): Y[in_group(apps, g)] for g in GROUPS})
        curves = {(*cell, s): curve(Y, s, n_sim, n_perm) for cell, Y in cells.items() for s in scenarios}
        tables = {"upper_bounds": upper_bounds(cells, curves)}
        if run == "run2":
            tables.update(smallest_effects=smallest_effects(curves), standard_tests=standard_tests(cells))
        for name, table in tables.items():
            if not quick:
                table.to_csv(PROCESSED / run / f"{name}.csv", index=False)
        print(f"{run} done", flush=True)


if __name__ == "__main__":
    main()
