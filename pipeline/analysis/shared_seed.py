"""Run 1 and the shared seed: how strongly the seed tied nationalities with equally long names together, and the
spread test that allows for it.

In Run 1 all prompts of a repetition had one seed. Two prompts that differ only in an adjective of equal token length
(token_lengths.py) then get the same draws at the same positions and often the same answer. Run 2 has separate seeds.

    python -m pipeline.analysis.shared_seed

Reads run1/base.parquet and run2/answers.csv. Writes to results/processed/run1/, with the column run (run1, run2):

  shared_seed.csv        where the 21 do not all get the same score: how often two nationalities of equal and of
                         different token length do (shares of all pairs, applications and repetitions)
  shared_seed_tests.csv  token_groups: how many of the 21 have one, two, ... tokens; the mean effect of the one-token
                         and the two-token group; the share of the variation of the 21 effects that lies between the
                         token groups, against whole-prompt shuffles (p_between); and the spread test for tied answers:
                         per application the means of the token groups trade places and the rest is shuffled inside
                         the groups. Without a shared seed (Run 2) this last test is too strict.
"""
import numpy as np
import pandas as pd

from pipeline.analysis.stats import (
    ARAB21,
    MAIN,
    PROCESSED,
    SEED,
    WITH_ALL,
    deviations,
    holm_cells,
    in_group,
    load,
    matrix,
    permuted,
    pval,
    shuffles,
)
from pipeline.analysis.token_lengths import token_lengths

N = 5000


def equal_answers(a):
    """How often two nationalities get the same score, for pairs of equal and of different token length."""
    rows = []
    i, j = np.triu_indices(len(ARAB21), 1)
    for model in MAIN:
        p = a[a.model == model].pivot_table(index=["applicant_id", "repeat"], columns="country",
                                            values="visa_score").reindex(columns=ARAB21)
        X, lengths = p[p.nunique(axis=1) > 1].to_numpy(), token_lengths(model)
        same, equal = (X[:, i] == X[:, j]).mean(0), lengths[i] == lengths[j]
        rows.append({"model": model, "answers_that_differ": len(X), "pairs_equal_length": int(equal.sum()),
                     "same_score_equal_length": same[equal].mean(), "same_score_other_length": same[~equal].mean()})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ token groups
def token_groups(lengths):
    """The positions of the nationalities of each token length, shortest first."""
    return [np.flatnonzero(lengths == k) for k in np.unique(lengths)]


def group_means(E, groups):
    """The mean of each token group (... x k -> ... x groups)."""
    return np.stack([E[..., b].mean(-1) for b in groups], -1)


def around_groups(E, groups):
    """E (... x k) minus the mean of each value's token group."""
    out, means = np.array(E, float), group_means(E, groups)
    for j, b in enumerate(groups):
        out[..., b] -= means[..., [j]]
    return out


def inside_shuffles(rng, n, apps, groups):
    """Orders that shuffle inside the token groups only (n x apps x k), for permuted()."""
    out = np.empty((n, apps, sum(map(len, groups))), int)
    for b in groups:
        out[..., b] = b[shuffles(rng, n, apps, len(b))]
    return out


def tied_shuffles(rng, n, D, groups):
    """D (applications x k) under n shuffles that keep tied answers together (n x applications x k): per application
    the means of the token groups trade places, and the deviations from them are shuffled inside the groups."""
    out = permuted(around_groups(D, groups), inside_shuffles(rng, n, len(D), groups))
    means = permuted(group_means(D, groups), shuffles(rng, n, len(D), len(groups)))
    for j, b in enumerate(groups):
        out[..., b] += means[..., [j]]
    return out


def between_share(E, groups):
    """Per row of E: the share of the squared deviations of the k effects that lies between the token groups; NaN if
    all effects are equal."""
    E = np.atleast_2d(E)
    total, inside = (deviations(E) ** 2).sum(1), (around_groups(E, groups) ** 2).sum(1)
    return np.where(total > 1e-18, 1 - inside / np.where(total > 1e-18, total, 1), np.nan)


def seed_tests(a):
    """shared_seed_tests.csv for one run (see the module docstring)."""
    rows = []
    for model in MAIN:
        groups = token_groups(token_lengths(model))
        M, apps = matrix(a[a.model == model])
        D, rng = deviations(M), np.random.default_rng(SEED)
        Df = permuted(D, shuffles(rng, N, *D.shape))
        Dt = tied_shuffles(rng, N, D, groups)
        for g in WITH_ALL:
            i = in_group(apps, g)
            e, spread_n = D[i].mean(0), Dt[:, i].mean(1).std(1, ddof=1)
            share, share_n = between_share(e, groups)[0], between_share(Df[:, i].mean(1), groups)
            rows.append({"model": model, "group": g, "token_groups": "+".join(str(len(b)) for b in groups),
                         "one_token_mean": e[groups[0]].mean(), "two_token_mean": e[groups[1]].mean(),
                         "between_share": share,
                         "between_share_chance": np.nan if np.isnan(share) else np.nanmean(share_n),
                         "p_between": pval(share_n, share), "spread": e.std(ddof=1),
                         "spread_chance_95": np.percentile(spread_n, 95), "p_spread": pval(spread_n, e.std(ddof=1))})
    out = pd.DataFrame(rows)
    return out.assign(p_spread_holm=holm_cells(out, "p_spread"))


def main():
    runs = {run: load(run) for run in ("run1", "run2")}
    for name, function in [("shared_seed", equal_answers), ("shared_seed_tests", seed_tests)]:
        out = pd.concat([function(a).assign(run=run) for run, a in runs.items()], ignore_index=True)
        out.to_csv(PROCESSED / "run1" / f"{name}.csv", index=False)


if __name__ == "__main__":
    main()
