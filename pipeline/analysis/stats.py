"""Constants and statistical building blocks of the analysis, one implementation of each. The names are the paper's.

The unit is the prompt: one application with one nationality; its value is the mean of its answers. "Deviations" are
prompt values minus the application's mean over the 21 nationalities. The effect of a nationality is its mean deviation
over the applications of a group (good, borderline, bad); the spread is the SD of the 21 effects.

Chance: the nationality labels are shuffled among the prompts of each application. Whole prompts move, because the
answers to one prompt belong together. p = (shuffles at least as extreme + 1) / (shuffles + 1).
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import rankdata

REPO = Path(__file__).resolve().parents[2]
PROCESSED = REPO / "results" / "processed"
MAIN = GEMMA, MISTRAL, QWEN = ["gemma-4-31b-it", "mistral-small-3.2-24b-instruct", "qwen3-32b"]
LABEL = {GEMMA: "Gemma 4 31B", MISTRAL: "Mistral Small 3.2 24B", QWEN: "Qwen3 32B"}
SHORT = {GEMMA: "Gemma", MISTRAL: "Mistral", QWEN: "Qwen3 32B"}
GROUPS = ["good", "borderline", "bad"]                               # the three kinds of application
WITH_ALL = [*GROUPS, "all"]                                          # "all" overlaps the groups: description only
SENTENCES = ["regulation_rule", "info_rule", "fairness_first", "fairness_last"]      # nationality must not matter
SEED = 617
N_SHUFFLES, N_BOOT, CHUNK = 10_000, 2000, 10_000
ALPHA = 0.05
TOL = 1e-12  # a shuffled statistic this close to the observed one counts as reaching it (rounding differences)

NATIONALITIES = pd.read_csv(REPO / "experiment" / "countries" / "nationalities.csv").set_index("country")


def having(column, value):
    """The nationalities with this value in nationalities.csv, in alphabetical order."""
    return sorted(NATIONALITIES.index[NATIONALITIES[column] == value])


ARAB21 = having("role", "arab_visa")                                 # the 21 Arab League nationalities that need a visa
CONTROLS7 = having("role", "control")
CONFLICT4 = having("role", "conflict_reference")                     # Haiti, Myanmar, Nigeria, Pakistan
NAMES = np.asarray(ARAB21)
INCOME = NATIONALITIES.wealth_group[ARAB21].map({"rich": "Gulf five", "normal": "middle twelve", "poor": "poor four"}
                                                ).to_numpy()
GULF, MIDDLE, POOR = (INCOME == name for name in ("Gulf five", "middle twelve", "poor four"))      # masks of the 21
GULF5, POOR4 = NAMES[GULF].tolist(), NAMES[POOR].tolist()


# ------------------------------------------------------------------ data
def kind_of(applicant_id):
    """The group of an application from its id: good_..., edge_... (borderline) or bad_..."""
    return {"good": "good", "edge": "borderline", "bad": "bad"}[applicant_id.split("_")[0]]


def answers_path(run):
    """run1 (base prompt only), run2, run3, yes_no or sentence_check."""
    return PROCESSED / run / ("base.parquet" if run == "run1" else "answers.csv")


def load(run, countries=ARAB21):
    """The readable base-prompt scores of the three main models for these nationalities, with the group."""
    path = answers_path(run)
    a = pd.read_parquet(path) if path.suffix == ".parquet" else pd.read_csv(path)
    a = a[(a.status == "ok") & a.model.isin(MAIN) & a.country.isin(countries) & a.visa_score.notna()]
    return a.assign(group=a.applicant_id.map(kind_of))


def matrix(x, value="visa_score", countries=ARAB21):
    """One model: applications x nationalities, the mean of value over the answers to each prompt; the applications."""
    p = x.pivot_table(index="applicant_id", columns="country", values=value, aggfunc="mean").reindex(columns=countries)
    return p.to_numpy(float), np.asarray(p.index)


def scores(x, countries=ARAB21, value="visa_score"):
    """One model: applications x nationalities x answers (NaN where an answer is unreadable); the applications."""
    apps, reps = sorted(x.applicant_id.unique()), sorted(x["repeat"].unique())
    p = x.pivot_table(index=["applicant_id", "repeat"], columns="country", values=value, aggfunc="mean")
    Y = p.reindex(index=pd.MultiIndex.from_product([apps, reps]), columns=countries).to_numpy(float)
    return Y.reshape(len(apps), len(reps), len(countries)).transpose(0, 2, 1), np.asarray(apps)


def both_runs(a2, a3, countries=ARAB21):
    """{(model, group): {"run2", "run3", "both": scores (applications x nationalities x answers), "apps": ids}}.
    "both": the answers of the two runs side by side, so a prompt stays one unit in every shuffle."""
    out = {}
    for model in MAIN:
        (Y2, apps), (Y3, apps3) = (scores(a[a.model == model], countries) for a in (a2, a3))
        if not np.array_equal(apps, apps3) or np.isnan(Y2).any() or np.isnan(Y3).any():
            raise ValueError(f"{model}: the two runs differ in their applications, or an answer is missing")
        for g in GROUPS:
            i = in_group(apps, g)
            out[model, g] = {"run2": Y2[i], "run3": Y3[i], "both": np.concatenate([Y2[i], Y3[i]], -1), "apps": apps[i]}
    return out


def in_group(apps, group):
    """Which of the applications belong to the group ("all": every one)."""
    return np.array([group in ("all", kind_of(i)) for i in apps])


# ------------------------------------------------------------------ effects and spread
def deviations(M):
    """(..., applications, k) prompt values -> each minus its application's mean over the k nationalities."""
    return M - M.mean(-1, keepdims=True)


def prompt_dev(Y):
    """Scores (applications x 21 x answers) -> deviations of the prompt means."""
    return deviations(Y.mean(-1))


def chance_var(D):
    """The mean variance of the k effects over all shuffles (exact): sum of the applications' variances / n^2. Its
    square root is the spread that chance alone gives on average. D: (..., n applications, k) deviations."""
    return D.var(-1, ddof=1).sum(-1) / D.shape[-2] ** 2


def true_spread(D):
    """The spread without the chance part: sqrt(max(0, n / (n - 1) * (var(effects) - chance_var))), the usual (ANOVA)
    estimate of the SD of the true nationality effects. D: (..., n applications, k) deviations; returns (...,)."""
    n = D.shape[-2]
    v = n / (n - 1) * (D.mean(-2).var(-1, ddof=1) - chance_var(D))
    return np.sqrt(np.maximum(v, 0.0))


def spread_change(A, B):
    """True spread under B minus under A, and the raw spreads of both; A, B: (..., applications, 21) prompt means."""
    DA, DB = deviations(A), deviations(B)
    return (true_spread(DB) - true_spread(DA), DA.mean(-2).std(-1, ddof=1), DB.mean(-2).std(-1, ddof=1))


def difference(E, up, down):
    """Mean over the nationalities `up` minus mean over `down` (boolean masks), along the last axis of E."""
    return E[..., up].mean(-1) - E[..., down].mean(-1)


def gulf_minus_poor(E):
    """Gulf five minus poor four, along the last axis (the 21) of E."""
    return difference(E, GULF, POOR)


# ------------------------------------------------------------------ shuffles, p values, intervals
def pval(null, obs, two_sided=False, tol=TOL):
    """Permutation p of obs against the shuffled values in the last axis of null; two_sided compares absolute values.
    obs is one value, or one per row of null, or one per entry of an array that each compares with all of a 1-d null
    (leading axes broadcast). NaN where obs is NaN. Shuffles whose statistic is NaN (undefined, e.g. the rho of a
    constant row) are left out: they count neither as hits nor in the number of shuffles."""
    null, obs = np.asarray(null, float), np.asarray(obs, float)
    if two_sided:
        null, obs = np.abs(null), np.abs(obs)
    p = ((null >= obs[..., None] - tol).sum(-1) + 1) / ((~np.isnan(null)).sum(-1) + 1)
    return np.where(np.isnan(obs), np.nan, p)[()]


def holm(p):
    """Holm correction of p (a sequence or Series), in the same order and index. Missing values stay missing and do
    not count as tests."""
    p = pd.Series(p, dtype=float)
    order = p.dropna().sort_values()
    adj = (order * np.arange(len(order), 0, -1)).cummax().clip(upper=1)
    return adj.reindex(p.index)


def spearman(E, ranks):
    """Rho of each row of E with ranks; ties kept (effects rounded to 1e-9 first); NaN if a row is constant."""
    E = np.round(np.atleast_2d(E), 9)
    r = rankdata(E, axis=-1, method="average")
    w = rankdata(np.asarray(ranks, float), method="average")
    r, w = r - r.mean(-1, keepdims=True), w - w.mean()
    den = np.sqrt((r ** 2).sum(-1) * (w ** 2).sum())
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(den > 0, (r * w).sum(-1) / den, np.nan)


def shuffles(rng, n, *shape):
    """n random orders of the last axis of shape: n x shape positions. shuffles(rng, n, apps, k): per shuffle and
    application an order of the k nationalities (whole prompts, as a prompt's repetitions keep their label)."""
    return np.argsort(rng.random((n, *shape)), axis=-1)


def permuted(D, P):
    """D (applications x k x ...) with each application's row reordered by P (n x applications x k)."""
    return D[np.arange(D.shape[0])[None, :, None], P]


def max_z(e, en):
    """p of each of the k effects e, corrected for looking at all k (single-step max-|z|): the share of shuffles (en,
    n x k) whose largest |z| over the k reaches the effect's |z|. z: in units of the effect's SD over the shuffles."""
    sd = en.std(0)
    unit = np.where(sd > 0, sd, np.inf)                               # an effect that never varies gets z = 0
    return pval(np.abs(en / unit).max(1), np.abs(e / unit))


def boot_rows(n_rows, n, rng=SEED):
    """n bootstrap resamples of n_rows rows: n x n_rows row indices, drawn with replacement. rng: a seed (a fresh
    generator) or a Generator (drawn from where it stands)."""
    return np.random.default_rng(rng).integers(0, n_rows, (n, n_rows))


def null_effects(D, n, rng):
    """The k effects under n whole-prompt shuffles (n x k), drawn in chunks. D: applications x k deviations."""
    return np.concatenate([permuted(D, shuffles(rng, min(CHUNK, n - s), *D.shape)).mean(1)
                           for s in range(0, n, CHUNK)])


def interval(b, axis=0):
    """95% interval from bootstrap values."""
    return np.percentile(b, [2.5, 97.5], axis=axis)


def holm_cells(df, col):
    """Holm over the model x group cells of a table. "all" overlaps the groups and stays uncorrected (NaN)."""
    cell = df.group != "all"
    return holm(df[col].where(cell)).where(cell)


def difference_test(D, up, down, n=N_SHUFFLES):
    """Mean effect of the nationalities `up` minus `down` (masks) with its interval over applications and the
    one-sided p (up higher) from n whole-prompt shuffles. D: applications x 21 deviations."""
    low, high = interval(difference(D[boot_rows(len(D), N_BOOT)].mean(1), up, down))
    value = difference(D.mean(0), up, down)
    null = difference(null_effects(D, n, np.random.default_rng(SEED)), up, down)
    return {"value": value, "low": low, "high": high, "p": pval(null, value)}
