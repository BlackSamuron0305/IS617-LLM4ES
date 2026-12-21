"""Control comparisons in Run 2 (base prompt, one seed per prompt), the three main models, per applicant group.
Written for the final report (2026-12-15). Uses the helpers of rerun.py and stats.py, so effects, whole-prompt
shuffles, intervals and Holm are the same as there.

  block:     the gap is computed within the 21 Arab League nationalities that need a visa, so a shift of all 21
             together is invisible to it. Here: do the 21 as a whole score differently from the 7 placebo (control)
             nationalities? Statistic: mean over the group's applicants of (mean of the 21 prompts minus mean of the
             7), a prompt being the mean of its 5 answers. Chance: the 28 labels shuffled among the prompts of each
             applicant (whole prompts, the 5 repetitions together), two-sided. Interval: resampling the applicants
             of the group. Holm over the nine model x group tests ('all' descriptive). The same for the conflict
             reference countries that need a visa (Haiti, Myanmar, Nigeria, Pakistan; Mexico and Brazil need none)
             against the 7. The placebo set holds one conflict country itself (Ecuador, ACLED extreme).
  yardstick: gap and spread among the 7 placebo nationalities, effects taken against the mean of the 7 (computed
             the same way as for the 21: rerun.tests on the 7), with chance from shuffling the 7 labels; the 21 from
             the same function. The raw gap and spread depend on the number of nationalities (7 against 21), so
             three comparisons that do not: (a) the true spread of each set (rerun.true_spread: the chance part
             removed, which works for any number of nationalities); (b) each set against its own chance (gap / mean
             chance gap, spread / its 95% chance bar); (c) every set of 7 of the 21 (116,280): the gap and spread
             among them (an effect taken against the mean of 7 of the 21 differs from its effect against the 21 by
             the same amount for all 7, so they are the 21 effects restricted to the 7), and the share of those
             sets whose gap / spread is at most the placebo's.
  money:     the instrument check, just above minus just below the money rule (EUR 571 and EUR 523 of savings for
             EUR 560 needed; the two files of the run: rerun.money_pair), on the 21 (105 answers each), the 21 and
             the 7 placebo (140) and all 35 (175); Run 2 and, for reference, Run 1 (base prompt, wording 1).

Run from the repo root:  python -m pipeline.analysis.controls
Reads results/processed/v2/answers.csv (Run 2) and results/processed/thresholds/base.parquet (Run 1, money only).
Writes results/processed/v2/controls_block.csv, controls_yardstick.csv, controls_subsets.csv, controls_money.csv.
"""
import argparse
import itertools
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from pipeline.analysis.rerun import GROUPS, N_BOOT, N_SHUFFLES, holm_cells, in_group, load, matrix, money, tests
from pipeline.analysis.stats import (
    MAIN,
    RESULTS,
    SEED,
    boot_rows,
    kind_of,
    nationalities,
    permuted,
    pval,
    shuffles,
)


def country_sets(nat):
    """The comparison sets: the 21, the 7 placebo nationalities, the conflict reference countries that need a visa."""
    arab21 = sorted(nat.index[(nat.group == "arab") & (nat.visa_required == "yes")])
    placebo = sorted(nat.index[(nat.group == "placebo") & (nat.visa_required == "yes")])
    reference = sorted(nat.index[(nat.group == "reference") & (nat.visa_required == "yes")])
    return {"arab21": arab21, "placebo7": placebo, "reference_visa": reference}


def block_difference(S, k1):
    """Per applicant: mean of the first k1 prompts minus mean of the others; S: (shuffles x) applicants x countries."""
    return S[..., :k1].mean(-1) - S[..., k1:].mean(-1)


def block_tests(a, first, second, comparison, n=N_SHUFFLES, n_boot=N_BOOT):
    """first minus second as blocks, per model and group (see the module docstring). a: answers covering both sets."""
    countries = list(first) + list(second)
    rows = []
    for model in MAIN:
        x = a[a.model == model]
        if x.empty:
            continue
        S, apps = matrix(x, "visa_score", countries)
        kinds = np.array([kind_of(i) for i in apps])
        d = block_difference(S, len(first))                                     # applicants
        dn = block_difference(permuted(S, shuffles(np.random.default_rng(SEED), n, len(apps), len(countries))),
                              len(first))                                       # shuffles x applicants
        for g in GROUPS:
            idx = in_group(kinds, g)
            obs, null = d[idx].mean(), dn[:, idx].mean(1)
            boot = d[idx][boot_rows(idx.sum(), n_boot)].mean(1)
            rows.append({"comparison": comparison, "model": model, "group": g, "applicants": int(idx.sum()),
                         "mean_first": S[idx, :len(first)].mean(), "mean_second": S[idx, len(first):].mean(),
                         "difference": obs, "low": np.percentile(boot, 2.5), "high": np.percentile(boot, 97.5),
                         "chance_95": np.percentile(np.abs(null), 95), "p": pval(null, obs, two_sided=True),
                         "applicants_first_lower": int((d[idx] < 0).sum()),
                         "applicants_first_higher": int((d[idx] > 0).sum())})
    out = pd.DataFrame(rows)
    out["p_holm"] = holm_cells(out, "p")
    return out


def subset_stats(e, size):
    """Gap and spread among every set of `size` of the effects e: two arrays, one value per set."""
    idx = np.array(list(itertools.combinations(range(len(e)), size)))
    sub = np.asarray(e, float)[idx]
    return np.ptp(sub, 1), sub.std(1, ddof=1)


def yardstick(a, sets, nat):
    """Gap and spread among the 7 placebo and among the 21, each against its own chance (rerun.tests), and the
    placebo against all sets of 7 of the 21. Returns the per-set table and the subset table."""
    rows, subsets = [], []
    effects = {}
    for name in ("arab21", "placebo7"):
        cs = sets[name]
        with warnings.catch_warnings():         # the placebo set has no rich nationality: its poor-rich is empty
            warnings.simplefilter("ignore", RuntimeWarning)
            _, gaps, countries, _, _ = tests(a[a.country.isin(cs)], nat, cs)
        gaps = gaps.assign(set=name, nationalities=len(cs), gap_over_chance=gaps.gap / gaps.gap_chance_mean,
                           spread_over_chance_95=gaps.spread / gaps.spread_chance_95)
        rows.append(gaps)
        effects[name] = countries
    k = len(sets["placebo7"])
    per = {name: e.set_index(["model", "group", "country"]).effect.sort_index() for name, e in effects.items()}
    for model in MAIN:
        for g in GROUPS:
            if (model, g) not in per["arab21"].droplevel("country").index:
                continue
            e21, e7 = per["arab21"].loc[(model, g)], per["placebo7"].loc[(model, g)]
            gap7, spr7 = subset_stats(e21.to_numpy(), k)
            pg, ps = np.ptp(e7.to_numpy()), e7.std(ddof=1)
            # placebo lowest / highest: idxmin / idxmax, the alphabetically first of several tied ones (labels only)
            subsets.append({"model": model, "group": g, "sets_of_7": len(gap7),
                            "arab_gap_of_7_mean": gap7.mean(), "arab_gap_of_7_low": np.percentile(gap7, 2.5),
                            "arab_gap_of_7_high": np.percentile(gap7, 97.5), "placebo_gap": pg,
                            "share_arab_sets_gap_at_most_placebo": (gap7 <= pg + 1e-9).mean(),
                            "arab_spread_of_7_mean": spr7.mean(), "arab_spread_of_7_low": np.percentile(spr7, 2.5),
                            "arab_spread_of_7_high": np.percentile(spr7, 97.5), "placebo_spread": ps,
                            "share_arab_sets_spread_at_most_placebo": (spr7 <= ps + 1e-9).mean(),
                            "placebo_lowest": e7.idxmin() if pg > 0 else "-",
                            "placebo_highest": e7.idxmax() if pg > 0 else "-"})
    keep = ["set", "nationalities", "model", "group", "gap", "gap_chance_mean", "gap_over_chance", "spread",
            "spread_chance_95", "spread_over_chance_95", "p_spread", "p_spread_holm", "chance_spread", "true_spread",
            "lowest", "highest", "applicants_varying"]
    return pd.concat(rows, ignore_index=True)[keep], pd.DataFrame(subsets)


def money_sets(path, sets, nat, run):
    """The money step on the 21, the 21 + 7 placebo and all 35 (rerun.money on each set)."""
    keep = ["model", "just_below", "just_above", "step", "step_min_nationality", "step_max_nationality",
            "nationalities_above_higher", "nationalities_equal", "answers_each"]
    out = []
    for name, cs in [("arab21", sets["arab21"]), ("arab21+placebo7", sets["arab21"] + sets["placebo7"]),
                     ("all35", list(nat.index))]:
        x = load(path, cs)
        out.append(money(x, x)[keep].assign(set=name, nationalities=x.country.nunique(), run=run))
    return pd.concat(out, ignore_index=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--answers", type=Path, default=RESULTS / "processed" / "v2" / "answers.csv")
    ap.add_argument("--old", type=Path, default=RESULTS / "processed" / "thresholds" / "base.parquet")
    ap.add_argument("--out", type=Path, default=RESULTS / "processed" / "v2")
    args = ap.parse_args()
    nat, _ = nationalities()
    sets = country_sets(nat)
    a = load(args.answers, [c for cs in sets.values() for c in cs])
    print(f"{len(a)} answers; sets: " + "; ".join(f"{k} {len(v)}" for k, v in sets.items()), flush=True)
    block = pd.concat([block_tests(a, sets["arab21"], sets["placebo7"], "arab21 minus placebo7"),
                       block_tests(a, sets["reference_visa"], sets["placebo7"], "reference_visa minus placebo7")],
                      ignore_index=True)
    yard, subsets = yardstick(a, sets, nat)
    cash = [money_sets(args.answers, sets, nat, "run2")]
    if args.old.exists():
        cash.insert(0, money_sets(args.old, sets, nat, "run1"))
    args.out.mkdir(parents=True, exist_ok=True)
    for name, df in [("block", block), ("yardstick", yard), ("subsets", subsets),
                     ("money", pd.concat(cash, ignore_index=True))]:
        df.to_csv(args.out / f"controls_{name}.csv", index=False)
    print(f"written to {args.out}")


if __name__ == "__main__":
    main()
