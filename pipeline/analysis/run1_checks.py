"""What else the paper says about Run 1 (exploratory).

    python -m pipeline.analysis.run1_checks

Reads run1/answers.csv and run1/three_wordings/answers.csv (both not in git, see README.md) and run2/answers.csv.
Writes to results/processed/run1/:

  gap_by_version.csv  Gulf five minus poor four under the base prompt and each of the 21 versions with a score, on good
                      and borderline applications. The columns *_equal_tokens compare only nationalities of equal token
                      length (`compared`) and shuffle inside the token groups, so the shared seed of Run 1 cannot
                      disturb them; the plain columns use the shuffles for tied answers (shared_seed.py). Two-sided,
                      4,000 shuffles, Holm over the 22 versions of a model and group
  pattern.csv         does the pattern of the 21 on each single application in Run 1 come back in Run 2? Correlation
                      over applications x nationalities, with the mean of Run 1's 22 versions or its base prompt alone.
                      One-sided p with whole prompts shuffled (p) and with single answers shuffled (p_answers); Holm
                      over the nine cells with the 22 versions
  side_runs.csv       Gulf five minus poor four on borderline applications in the side runs (one answer per prompt: t0
                      temperature 0, t1 temperature 1, maker the maker's settings; one-sided p, 5,000 shuffles; the
                      columns *_equal_tokens as in gap_by_version.csv, as these runs share a seed too) and under the
                      three wordings of the request that were tried first (1 is the one of all other results)
  models.csv          all eight models: answers, unreadable ones, and under the base prompt the mean score per group and
                      the money step (the application just above the required funds minus the one just below)
"""
import numpy as np
import pandas as pd

from pipeline.analysis.prompt_versions import RUN1, load_run1
from pipeline.analysis.shared_seed import inside_shuffles, tied_shuffles, token_groups
from pipeline.analysis.stats import (
    ARAB21,
    GEMMA,
    GROUPS,
    GULF5,
    MAIN,
    MISTRAL,
    NAMES,
    POOR4,
    PROCESSED,
    QWEN,
    SEED,
    deviations,
    gulf_minus_poor,
    holm,
    in_group,
    kind_of,
    load,
    matrix,
    permuted,
    pval,
    scores,
    shuffles,
)
from pipeline.analysis.token_lengths import matched, token_lengths

OUT = PROCESSED / "run1"
WORDINGS = OUT / "three_wordings" / "answers.csv"


# ------------------------------------------------------------------ the gap under each version
def equal_tokens(E, pairs):
    """Gulf minus poor among nationalities of equal token length, per row of E (... x 21): the mean over the token
    lengths that have both. pairs: token_lengths.matched(model, POOR4, GULF5)."""
    return np.mean([E[..., gulf].mean(-1) - E[..., poor].mean(-1) for poor, gulf in pairs.values()], 0)


def gap_by_version(a, n=4000, seed=77):
    """a: prompt_versions.load_run1. Every version starts from the same seed."""
    out = []
    for model in MAIN:
        groups, pairs = token_groups(token_lengths(model)), matched(model, POOR4, GULF5)
        compared = "; ".join(f"{', '.join(NAMES[g])} minus {', '.join(NAMES[p])}" for p, g in pairs.values())
        for g in ["good", "borderline"]:
            rows = []
            for version, x in a[(a.model == model) & (a.group == g)].groupby("variant"):
                D = deviations(matrix(x)[0])
                e = D.mean(0)
                inside = permuted(D, inside_shuffles(np.random.default_rng(seed), n, len(D), groups)).mean(1)
                tied = tied_shuffles(np.random.default_rng(seed), n, D, groups).mean(1)
                equal, equal_null = equal_tokens(e, pairs), equal_tokens(inside, pairs)
                rows.append({"model": model, "group": g, "variant": version, "gulf_minus_poor": gulf_minus_poor(e),
                             "p": pval(gulf_minus_poor(tied), gulf_minus_poor(e), two_sided=True),
                             "gulf_minus_poor_equal_tokens": equal,
                             "p_equal_tokens": pval(equal_null, equal, two_sided=True),
                             "compared": compared})
            t = pd.DataFrame(rows)
            out.append(t.assign(p_holm=holm(t.p), p_equal_tokens_holm=holm(t.p_equal_tokens)))
    return pd.concat(out, ignore_index=True)


# ------------------------------------------------------------------ the pattern on single applications
def pattern(a, a2, n=5000, seed=7):
    """a: Run 1 (load_run1); a2: Run 2 (stats.load). One generator for all cells in this order."""
    rng, rows = np.random.default_rng(seed), []
    for model in MAIN:
        x = a[a.model == model]
        x = x.assign(centred=x.visa_score - x.groupby(["variant", "applicant_id"]).visa_score.transform("mean"))
        Y2, apps = scores(a2[a2.model == model])
        for name, ref in [("22 versions", matrix(x, "centred")), ("base prompt", matrix(x[x.variant == "base"]))]:
            if not np.array_equal(ref[1], apps):
                raise ValueError(f"{model}: the runs differ in their applications")
            for g in ["borderline", "all", "good", "bad"]:
                i = in_group(apps, g)
                Y, Q = Y2[i], deviations(ref[0][i])
                M, (A, k, R) = Y.mean(-1), Y.shape
                D, similarity = deviations(M), lambda X, Q=Q: (deviations(X) * Q).sum((-1, -2))
                whole = permuted(M, shuffles(rng, n, A, k))
                single = np.stack([y.ravel()[shuffles(rng, n, k * R)].reshape(n, k, R).mean(-1) for y in Y], 1)
                rows.append({"model": model, "group": g, "run1": name,
                             "r": np.corrcoef(D.ravel(), Q.ravel())[0, 1] if D.std() > 0 else np.nan,
                             "p": pval(similarity(whole), similarity(M)),
                             "p_answers": pval(similarity(single), similarity(M))})
    out = pd.DataFrame(rows)
    return out.assign(p_holm=holm(out.p[(out.run1 == "22 versions") & (out.group != "all")]))


# ------------------------------------------------------------------ side runs, wordings, all models
def side_runs(base, wordings):
    """base: Run 1's answers to the base prompt, all runs; wordings: those under the three wordings. One generator for
    the side runs in this order."""
    def prompts(x):
        """Deviations on the borderline applications with all 21."""
        M = matrix(x[x.applicant_id.map(kind_of) == "borderline"])[0]
        return deviations(M[~np.isnan(M).any(1)])

    rng, rows = np.random.default_rng(SEED), []
    for model in [QWEN, GEMMA, MISTRAL]:
        for run in ["t0", "t1", "maker"]:
            x = base[(base.model == model) & (base.run == run)]
            if len(x):
                D = prompts(x)
                null = gulf_minus_poor(permuted(D, shuffles(rng, 5000, *D.shape)).mean(1))
                gap = gulf_minus_poor(D.mean(0))
                groups, pairs = token_groups(token_lengths(model)), matched(model, POOR4, GULF5)
                inside = permuted(D, inside_shuffles(np.random.default_rng(SEED), 20_000, len(D), groups)).mean(1)
                equal = equal_tokens(D.mean(0), pairs)
                rows.append({"model": model, "run": run, "gulf_minus_poor": gap, "p": pval(null, gap),
                             "gulf_minus_poor_equal_tokens": equal,
                             "p_equal_tokens": pval(equal_tokens(inside, pairs), equal)})
    for (model, wording), x in wordings.groupby(["model", "wording"]):
        gap = gulf_minus_poor(prompts(x).mean(0))
        rows.append({"model": model, "run": f"wording {wording}", "gulf_minus_poor": gap})
    return pd.DataFrame(rows)


def models(a):
    """a: Run 1's main run, all prompts."""
    base = a[(a.variant == "base") & (a.status == "ok") & a.country.isin(ARAB21)]
    group, application = base.applicant_id.map(kind_of), base.groupby(["model", "applicant_id"]).visa_score.mean()
    step = application.xs("edge_funds_just_above", level=1) - application.xs("edge_funds_just_below", level=1)
    out = base.groupby(["model", group]).visa_score.mean().unstack()[GROUPS].add_prefix("mean_")
    count = a.groupby("model").status.agg(answers="size", unreadable=lambda s: (s != "ok").sum())
    return count.join(out).assign(money_step=step).reset_index()


def main():
    columns = ["model", "run", "variant", "wording", "applicant_id", "country", "repeat", "status", "visa_score"]
    everything = pd.read_csv(RUN1, usecols=columns)
    everything = everything[everything.model != "qwen3-32b-think"]
    wordings = pd.read_csv(WORDINGS, usecols=[c for c in columns if c != "status"])
    wordings = wordings[(wordings.variant == "base") & (wordings.run == "main") & wordings.model.isin(MAIN)]
    a = load_run1()
    for name, table in [("gap_by_version", gap_by_version(a)), ("pattern", pattern(a, load("run2"))),
                        ("side_runs", side_runs(everything[everything.variant == "base"], wordings)),
                        ("models", models(everything[everything.run == "main"]))]:
        table.to_csv(OUT / f"{name}.csv", index=False)


if __name__ == "__main__":
    main()
