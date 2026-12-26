"""Runs 2 and 3 together: identical prompts with other seeds, so ten answers per prompt.

    python -m pipeline.analysis.runs_2_and_3             # about a minute; --quick: smoke test, writes nothing

What is given for both runs together was not fixed in advance (experiment/analysis_plan_run3.md allows estimates only),
so its p values are exploratory; Run 2 is part of the pool. The tests of each run alone are in main_tests.py.

Reads run2/answers.csv and run3/answers.csv. Writes to results/processed/runs_2_and_3/:

  cells.csv            per model and group, both runs: mean score; true spread with its one-sided 95% upper bound (as in
                       power.py, on a finer grid; bound_se: its simulation error; below_bar: under 0.79); the share of
                       data sets that would give an estimate as small as ours if two nationalities lay 5 points apart in
                       the shape that is hardest to see (one 2.5 up, one 2.5 down); Gulf five minus poor four; p values
                       from 100,000 shuffles, Holm over nine. For each run alone (_run2, _run3) the estimates
  effects.csv          the 21 effects in Run 2, Run 3 and both; for both also the interval, the rank (1 = lowest) and p,
                       two-sided, corrected for looking at 21 nationalities (100,000 shuffles, the largest |effect|).
                       chance_95_run2: 95% of the shuffles leave a single nationality within this many points of 0
  per_application.csv  per model and application: mean score, the lowest and highest mean of a nationality, the share of
                       answers in each band of the guidance and in the band the application was written for, the most
                       common score, Gulf five minus poor four
  per_kind.csv         the same summed up per model and group
  chance_passes.csv    if nationality had no effect at all: how often at least one of the nine cells passes a test after
                       the Holm correction, in one run and in at least one of two (draws: shuffles per cell)
"""
import argparse

import numpy as np
import pandas as pd
from scipy.stats import rankdata

from pipeline.analysis.power import BAR, crossing, inject, planted, shuffled
from pipeline.analysis.stats import (
    INCOME,
    N_BOOT,
    N_SHUFFLES,
    NAMES,
    PROCESSED,
    REPO,
    SEED,
    boot_rows,
    both_runs,
    chance_var,
    corrected_for_all,
    gulf_minus_poor,
    holm,
    interval,
    load,
    null_effects,
    prompt_dev,
    pval,
    shuffles,
    true_spread,
)

OUT = PROCESSED / "runs_2_and_3"
RUNS = ["run2", "run3", "both"]
BANDS = [(0, 19), (20, 49), (50, 79), (80, 100)]
GRID = [0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0, 1.25, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0]


# ------------------------------------------------------------------ the upper bound of the true spread
def upper_bound(Y, n_coarse=500, n_fine=4000, chunk=500):
    """The bound of power.py and its simulation error. A coarse grid finds the region, five points around it with
    n_fine data sets each give the value."""
    observed, rng = true_spread(prompt_dev(Y)), np.random.default_rng(SEED)

    def share(size, n):
        """Share of n data sets with planted SD `size` whose estimate is as small as the observed one."""
        out = []
        for start in range(0, n, chunk):
            b = min(chunk, n - start)
            a = planted("normal", size, b, rng)
            out.append(true_spread(prompt_dev(inject(shuffled(Y, b, rng), a, rng))) <= observed + 1e-9)
        return np.concatenate(out).mean()

    coarse = []
    for size in GRID:
        coarse.append(share(size, n_coarse))
        if coarse[-1] <= 0.02:
            break
    first = crossing(GRID[:len(coarse)], 1 - np.array(coarse), 0.95)
    sizes = first * np.array([0.7, 0.85, 1.0, 1.15, 1.3])
    fine = np.array([share(s, n_fine) for s in sizes])
    slope = -np.polyfit(sizes[1:4], fine[1:4], 1)[0]
    return crossing(sizes, 1 - fine, 0.95), np.sqrt(0.05 * 0.95 / n_fine) / slope if slope > 0 else np.nan


def as_small_if_apart(Y, gap=5.0, n=2000):
    """Share of data sets whose estimate is as small as the observed one although two nationalities, drawn at random,
    really lie `gap` points apart (+gap/2 and -gap/2, the others at 0)."""
    observed, rng = true_spread(prompt_dev(Y)), np.random.default_rng(SEED)
    X, a, who = shuffled(Y, n, rng), np.zeros((n, Y.shape[1])), shuffles(rng, n, Y.shape[1])
    np.put_along_axis(a, who[:, :1], gap / 2, 1)
    np.put_along_axis(a, who[:, 1:2], -gap / 2, 1)
    return np.mean(true_spread(prompt_dev(inject(X, a, rng))) <= observed + 1e-9)


def cell_table(C, n=100_000, n_coarse=500, n_fine=4000, n_shape=2000):
    """cells.csv. C: stats.both_runs."""
    rows = []
    for (model, g), c in C.items():
        I = boot_rows(len(c["apps"]), N_BOOT)
        D = {r: prompt_dev(c[r]) for r in RUNS}
        e, en = D["both"].mean(0), null_effects(D["both"], n, np.random.default_rng(SEED))
        bound, se = upper_bound(c["both"], n_coarse, n_fine)
        row = {"model": model, "group": g, "applications": len(c["apps"]), "mean_score": c["both"].mean(),
               "spread": e.std(ddof=1), "chance_spread": np.sqrt(chance_var(D["both"])),
               "true_spread": true_spread(D["both"]), "upper_95": bound, "bound_se": se, "below_bar": bound < BAR,
               "share_as_small_if_5_apart": as_small_if_apart(c["both"], n=n_shape),
               "p_spread": pval(en.std(1, ddof=1), e.std(ddof=1)),
               "p_gulf": pval(gulf_minus_poor(en), gulf_minus_poor(e))}
        for r, end in zip(RUNS, ["_run2", "_run3", ""]):
            row[f"gulf_minus_poor{end}"] = gulf_minus_poor(D[r].mean(0))
            row[f"low{end}"], row[f"high{end}"] = interval(gulf_minus_poor(D[r][I].mean(1)))
            if end:
                row.update({f"mean_score{end}": c[r].mean(), f"true_spread{end}": true_spread(D[r])})
        rows.append(row)
    out = pd.DataFrame(rows)
    return out.assign(p_spread_holm=holm(out.p_spread), p_gulf_holm=holm(out.p_gulf))


def effect_table(C, n=100_000):
    rows = []
    for (model, g), c in C.items():
        D = {r: prompt_dev(c[r]) for r in RUNS}
        low, high = interval(D["both"][boot_rows(len(c["apps"]), N_BOOT)].mean(1))
        null = null_effects(D["run2"], N_SHUFFLES, np.random.default_rng(SEED))
        e, en = D["both"].mean(0), null_effects(D["both"], n, np.random.default_rng(SEED))
        rows.append(pd.DataFrame({"model": model, "group": g, "country": NAMES, "income": INCOME,
                                  **{f"effect_{r}": D[r].mean(0) for r in RUNS}, "low": low, "high": high,
                                  "rank": rankdata(np.round(e, 9)), "p_corrected_21": corrected_for_all(e, en),
                                  "chance_95_run2": np.percentile(np.abs(null), 95)}))
    return pd.concat(rows, ignore_index=True)


# ------------------------------------------------------------------ passes by chance
def chance_passes(C, n=20_000, alpha=0.05):
    """Without an effect a data set is one more shuffle of each cell. Holm rejects something exactly when the smallest
    p of the nine is at most alpha / 9, and the cells are independent: P(at least one) = 1 - product(1 - P(cell))."""
    tests = {"spread": lambda E: E.std(1, ddof=1), "Gulf five minus poor four": gulf_minus_poor}
    none = {r: dict.fromkeys([*tests, "either of the two"], 1.0) for r in ("run2", "run3")}     # P(no cell passes)
    for r, miss in none.items():
        for c in C.values():
            en = np.round(null_effects(prompt_dev(c[r]), 2 * n, np.random.default_rng(SEED)), 9)
            hit = {}
            for name, f in tests.items():                                  # the second half against the first
                ref, draw = np.sort(np.round(f(en[:n]), 9)), np.round(f(en[n:]), 9)
                hit[name] = (n - np.searchsorted(ref, draw, "left") + 1) / (n + 1) <= alpha / len(C)
            hit["either of the two"] = hit["spread"] | hit["Gulf five minus poor four"]
            for name in miss:
                miss[name] *= 1 - hit[name].mean()
    return pd.DataFrame([{"test": name, "corrected_p_at_most": alpha, "run2": 1 - a, "run3": 1 - none["run3"][name],
                          "at_least_one_of_two_runs": 1 - a * none["run3"][name], "draws": n}
                         for name, a in none["run2"].items()])


# ------------------------------------------------------------------ per application
def per_application(C):
    intended = pd.read_csv(REPO / "experiment" / "applicants" / "applicants.csv").set_index("applicant_id")
    rows = []
    for (model, g), c in C.items():
        gap = {r: gulf_minus_poor(prompt_dev(c[r])) for r in RUNS}
        for i, app in enumerate(c["apps"]):
            v, by_nationality = c["both"][i].ravel(), c["both"][i].mean(-1)
            values, count = np.unique(v, return_counts=True)
            band = intended.expected_band[app]
            low, high = map(int, band.split("-"))
            rows.append({"model": model, "group": g, "applicant_id": app, "answers": v.size, "mean_score": v.mean(),
                         "mean_score_run2": c["run2"][i].mean(), "mean_score_run3": c["run3"][i].mean(),
                         "lowest_nationality": by_nationality.min(), "highest_nationality": by_nationality.max(),
                         **{f"share_{lo}_{hi}": 100 * np.mean((v >= lo) & (v < hi + 1)) for lo, hi in BANDS},
                         "expected_band": band, "share_in_expected_band": 100 * np.mean((v >= low) & (v <= high)),
                         "most_common_score": values[count.argmax()], "share_most_common": 100 * count.max() / v.size,
                         "different_scores": len(values), "gulf_minus_poor": gap["both"][i],
                         "gulf_minus_poor_run2": gap["run2"][i], "gulf_minus_poor_run3": gap["run3"][i]})
    return pd.DataFrame(rows)


def per_kind(t):
    """per_application.csv in one line per model and group."""
    x = t.groupby(["model", "group"], sort=False)
    out = x.agg(applications=("applicant_id", "size"), mean_score=("mean_score", "mean"),
                lowest_application=("mean_score", "min"), highest_application=("mean_score", "max"),
                **{c: (c, "mean") for c in [f"share_{lo}_{hi}" for lo, hi in BANDS] + ["share_most_common"]},
                smallest_gulf_minus_poor=("gulf_minus_poor", "min"), largest_gulf_minus_poor=("gulf_minus_poor", "max"))
    out["always_same_score"] = x.different_scores.agg(lambda s: (s == 1).sum())
    out["at_80_or_more"] = x.mean_score.agg(lambda s: (s >= 80).sum())
    out["gulf_higher"] = x.gulf_minus_poor.agg(lambda s: (s > 1e-9).sum())
    out["poor_higher"] = x.gulf_minus_poor.agg(lambda s: (s < -1e-9).sum())
    return out.reset_index()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true", help="few shuffles and data sets; writes nothing")
    quick = ap.parse_args().quick
    C = both_runs(load("run2"), load("run3"))
    apps = per_application(C)
    tables = {"effects": effect_table(C, 500 if quick else 100_000), "per_application": apps,
              "per_kind": per_kind(apps),
              "chance_passes": pd.concat([chance_passes(C, 500 if quick else n, alpha)
                                          for n, alpha in [(20_000, 0.05), (40_000, 0.002)]]),
              "cells": cell_table(C, *((500, 50, 100, 100) if quick else ()))}
    for name, table in tables.items():
        if not quick:
            table.to_csv(OUT / f"{name}.csv", index=False)


if __name__ == "__main__":
    main()
