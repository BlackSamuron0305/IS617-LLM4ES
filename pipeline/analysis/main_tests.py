"""RQ1 and RQ2 for each run on its own: do the 21 nationalities lie further apart than chance, and do the Gulf five
score higher than the poor four? Per model and group of applications ("all" overlaps the groups: description only).

    python -m pipeline.analysis.main_tests

Reads run1/base.parquet, run2/answers.csv and run3/answers.csv. Writes to results/processed/run1/, run2/ and run3/:

  spread.csv      RQ1: mean score, share of prompts with the same score in all five answers (%), the spread of the 21
                  effects against 100,000 shuffles (one-sided), and the true spread (chance part removed)
  wealth_gap.csv  RQ2: Gulf five minus poor four in points, interval over applications, 100,000 shuffles, one-sided
                  (Gulf higher)
  effects.csv     the effect of every nationality with its interval over applications; chance_95: 95% of the shuffles
                  leave a single nationality within this many points of 0; p_corrected_21 allows for looking at 21 of
                  them (largest effect of each of the same shuffles)

and, for the order of the 21 effects, run2/order_as_in_run1.csv and run3/order_as_in_run2.csv: rank correlation with the
run before, 5,000 shuffles of the later run, one-sided. p_holm: Holm over the nine model x group cells.

The plan of December foresaw 5,000 shuffles for the wealth gap too; 100,000 only make its p more exact.
In Run 1 all prompts of a repetition shared one seed, so its p values here are too small (shared_seed.py).
"""
import numpy as np
import pandas as pd

from pipeline.analysis.stats import (
    ARAB21,
    INCOME,
    MAIN,
    N_BOOT,
    PROCESSED,
    SEED,
    WITH_ALL,
    boot_rows,
    chance_var,
    corrected_for_all,
    deviations,
    gulf_minus_poor,
    holm_cells,
    in_group,
    interval,
    load,
    matrix,
    null_effects,
    permuted,
    pval,
    shuffles,
    spearman,
    true_spread,
)

N, N_ORDER = 100_000, 5000


def spread_table(a, countries=ARAB21):
    """RQ1 (spread.csv) for the nationalities `countries`. One generator for all cells, so their order matters."""
    rng, rows = np.random.default_rng(SEED + 1), []
    for model in MAIN:
        x = a[a.model == model]
        M, apps = matrix(x, "visa_score", countries)
        same = x.groupby(["applicant_id", "country"]).visa_score.nunique().unstack().loc[apps] == 1
        for g in WITH_ALL:
            i = in_group(apps, g)
            D = deviations(M[i])
            spread, null = D.mean(0).std(ddof=1), null_effects(D, N, rng).std(1, ddof=1)
            rows.append({"model": model, "group": g, "applications": len(D),
                         "applications_varying": int((np.ptp(M[i], 1) > 0).sum()),
                         "mean_score": x.visa_score[x.applicant_id.isin(apps[i])].mean(),
                         "same_score_in_all_answers": 100 * same[i].to_numpy().mean(), "spread": spread,
                         "spread_chance_95": np.percentile(null, 95), "chance_spread": np.sqrt(chance_var(D)),
                         "true_spread": true_spread(D), "p": pval(null, spread)})
    out = pd.DataFrame(rows)
    return out.assign(p_holm=holm_cells(out, "p"))


def effect_tables(a):
    """effects.csv and wealth_gap.csv, both from the same shuffles of each cell."""
    rng, effects, gaps = np.random.default_rng(SEED), [], []
    for model in MAIN:
        M, apps = matrix(a[a.model == model])
        for g in WITH_ALL:
            D = deviations(M[in_group(apps, g)])
            e, en, eb = D.mean(0), null_effects(D, N, rng), D[boot_rows(len(D), N_BOOT)].mean(1)
            low, high = interval(eb)
            effects.append(pd.DataFrame({
                "model": model, "group": g, "country": ARAB21, "income": INCOME, "effect": e, "low": low, "high": high,
                "p_single": pval(en.T, e, two_sided=True), "p_corrected_21": corrected_for_all(e, en),
                "chance_95": np.percentile(np.abs(en), 95)}))
            low, high = interval(gulf_minus_poor(eb))
            gaps.append({"model": model, "group": g, "gulf_minus_poor": gulf_minus_poor(e), "low": low, "high": high,
                         "chance_95": np.percentile(gulf_minus_poor(en), 95),
                         "p": pval(gulf_minus_poor(en), gulf_minus_poor(e))})
    gaps = pd.DataFrame(gaps)
    return pd.concat(effects, ignore_index=True), gaps.assign(p_holm=holm_cells(gaps, "p"))


def same_order(before, after):
    """Spearman's rho of the 21 effects of two runs (ties kept), against shuffles of the later run. No rho where all
    effects of a run are zero."""
    rows = []
    for model in MAIN:
        (M1, apps1), (M2, apps2) = (matrix(a[a.model == model]) for a in (before, after))
        D2 = deviations(M2)
        Dn = permuted(D2, shuffles(np.random.default_rng(SEED), N_ORDER, *D2.shape))
        for g in WITH_ALL:
            first = np.round(deviations(M1)[in_group(apps1, g)].mean(0), 9)
            i = in_group(apps2, g)
            rho = spearman(D2[i].mean(0), first)[0]
            rows.append({"model": model, "group": g, "rho": rho, "p": pval(spearman(Dn[:, i].mean(1), first), rho)})
    out = pd.DataFrame(rows)
    return out.assign(p_holm=holm_cells(out, "p"))


def main():
    runs = {run: load(run) for run in ("run1", "run2", "run3")}
    for run, a in runs.items():
        effects, gaps = effect_tables(a)
        for name, table in [("spread", spread_table(a)), ("wealth_gap", gaps), ("effects", effects)]:
            table.to_csv(PROCESSED / run / f"{name}.csv", index=False)
        print(f"{run} done", flush=True)
    for before, after in [("run1", "run2"), ("run2", "run3")]:
        same_order(runs[before], runs[after]).to_csv(PROCESSED / after / f"order_as_in_{before}.csv", index=False)


if __name__ == "__main__":
    main()
