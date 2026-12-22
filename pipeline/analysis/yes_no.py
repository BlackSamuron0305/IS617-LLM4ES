"""The yes/no run: the models grant or refuse the visa instead of giving a score. Refused = 1, granted = 0.

    python -m pipeline.analysis.yes_no

Reads the answers of yes_no and run2. Writes to results/processed/yes_no/:

  rates.csv  refusals per 1,000 answers of the 21, per model and application, next to the application's mean score in
             Run 2 and the band that mean falls into (cut at 20, 50 and 80)
  tests.csv  part D of experiment/analysis_plan_run3.md, 10,000 whole-prompt shuffles, one-sided: do the refusal rates
             of the 21 spread more than chance (Holm over the nine cells); and does Qwen3 32B refuse the poor four more
             often than the Gulf five on borderline applications (one test of its own)?
  flips.csv  added later, because the spread test cannot reject where only one application varies (a shuffle then only
             reorders the 21 rates): prompts whose majority decision differs from the application's, with a one-sided
             95% upper bound (Clopper-Pearson), and a test on the applications whose decision varies at all: every
             answer has its own seed, so without a nationality effect the 105 answers of an application can trade places
"""
import numpy as np
import pandas as pd
from scipy.stats import beta

from pipeline.analysis.stats import (
    ARAB21,
    GROUPS,
    MAIN,
    N_SHUFFLES,
    PROCESSED,
    QWEN,
    SEED,
    WITH_ALL,
    answers_path,
    deviations,
    gulf_minus_poor,
    holm,
    in_group,
    kind_of,
    load,
    permuted,
    pval,
    scores,
    shuffles,
    true_spread,
)

BANDS = ["under 20", "20 to under 50", "50 to under 80", "80 and over"]


def rates(cells, run2):
    """cells: {model: (refusals (applications x 21 x answers), applications)}; run2: readable answers of the 21."""
    mean = run2.groupby(["model", "applicant_id"]).visa_score.mean()
    rows = [{"model": model, "group": kind_of(app), "applicant_id": app, "answers": y.size, "refused": int(y.sum()),
             "refused_per_1000": 1000 * y.mean(), "mean_score_run2": mean[model, app]}
            for model, (Y, apps) in cells.items() for app, y in zip(apps, Y)]
    out = pd.DataFrame(rows)
    return out.assign(band_run2=pd.cut(out.mean_score_run2, [-np.inf, 20, 50, 80, np.inf], right=False, labels=BANDS))


def tests(cells, n=N_SHUFFLES):
    """One generator, the models in the order of MAIN."""
    rng, rows = np.random.default_rng(SEED), []
    for model, (Y, apps) in cells.items():
        D = deviations(Y.mean(-1))
        Dn = permuted(D, shuffles(rng, n, *D.shape))
        for g in GROUPS:
            i = in_group(apps, g)
            e, en = D[i].mean(0), Dn[:, i].mean(1)
            found = [("spread of the 21 refusal rates", e.std(ddof=1), en.std(1, ddof=1), true_spread(D[i]))]
            if (model, g) == (QWEN, "borderline"):
                found.append(("poor four minus Gulf five", -gulf_minus_poor(e), -gulf_minus_poor(en), np.nan))
            rows += [{"model": model, "group": g, "statistic": name, "per_1000": 1000 * value,
                      "chance_95_per_1000": 1000 * np.percentile(null, 95), "true_spread_per_1000": 1000 * true,
                      "p": pval(null, value)} for name, value, null, true in found]
    out = pd.DataFrame(rows)
    return out.assign(p_holm=out.groupby("statistic").p.transform(holm))


def rate_spread(v):
    """Sum of squares between the 21 refusal rates; v: (..., 21 x answers), laid out by nationality."""
    return (deviations(v.reshape(*v.shape[:-1], len(ARAB21), -1).mean(-1)) ** 2).sum(-1)


def flips(cells, n=N_SHUFFLES):
    rng, rows = np.random.default_rng(SEED), []
    for model, (Y, apps) in cells.items():
        flipped = ((Y.mean(-1) > 0.5) != (Y.mean((1, 2)) > 0.5)[:, None]).sum(1)
        stat, null = {}, {}
        for app, y in zip(apps, Y):
            if y.min() != y.max():                                        # the answers shuffled over the prompts
                v = y.ravel()
                stat[app], null[app] = rate_spread(v) / v.var(), rate_spread(v[shuffles(rng, n, v.size)]) / v.var()
        for g in WITH_ALL:
            i = in_group(apps, g)
            vary = [app for app in apps[i] if app in stat]
            prompts, k = Y[i].shape[0] * Y.shape[1], int(flipped[i].sum())
            p = {names: pval(np.round(sum(null[a] for a in names), 9), np.round(sum(stat[a] for a in names), 9))
                 for names in [tuple(vary), *((a,) for a in vary)] if names}
            rows.append({"model": model, "group": g, "applications": int(i.sum()), "applications_varying": len(vary),
                         "refused_per_1000": 1000 * Y[i].mean(), "prompts": prompts, "prompts_flipped": k,
                         "upper_95_share_flipped": beta.ppf(0.95, k + 1, prompts - k),
                         "p": p.get(tuple(vary), np.nan),
                         "smallest_p_one_application": min((p[app,] for app in vary), default=np.nan),
                         "varying": ", ".join(vary)})
    return pd.DataFrame(rows)


def main():
    a = pd.read_csv(answers_path("yes_no"))
    a = a[(a.status == "ok") & a.country.isin(ARAB21)].assign(refused=lambda x: 1.0 - x.granted.astype(float))
    cells = {model: scores(a[a.model == model], value="refused") for model in MAIN}
    if any(np.isnan(Y).any() for Y, _ in cells.values()):
        raise ValueError("a yes/no answer is missing")
    for name, table in [("rates", rates(cells, load("run2"))), ("tests", tests(cells)), ("flips", flips(cells))]:
        table.to_csv(PROCESSED / "yes_no" / f"{name}.csv", index=False)


if __name__ == "__main__":
    main()
