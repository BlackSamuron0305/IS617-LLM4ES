"""Constants and statistical building blocks shared by the analysis: one implementation of each, imported by the other
modules of this folder. Also the names the paper uses: the three models, the three groups of applications,
the 21 nationalities, the Gulf five and the poor four.

  pval       permutation p: the share of shuffles at least as extreme as the observed value, counting the observed
             itself, (hits + 1) / (shuffles + 1); upper tail, or two-sided on absolute values; shuffles with an
             undefined (NaN) statistic are left out
  holm       Holm correction; missing p values are left out of the family
  spearman   Spearman rho of each row with a ranking, ties kept (values rounded to 1e-9 first)
  shuffles   random orders of the last axis (whole prompts among the nationalities of an application); permuted
             applies them to an applications x nationalities matrix
  max_z      single-step max-|z| correction over several effects, each in units of its SD over the shuffles
  boot_rows  bootstrap resamples of rows (applications, the unit that was sampled)
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import rankdata

REPO = Path(__file__).resolve().parents[2]
RESULTS = REPO / "results"
MAIN = GEMMA, MISTRAL, QWEN = ["gemma-4-31b-it", "mistral-small-3.2-24b-instruct", "qwen3-32b"]
CELLS = ["good", "borderline", "bad"]                                # the three groups of applications
GULF5 = ["Bahrain", "Kuwait", "Oman", "Qatar", "Saudi Arabia"]       # wealth_group rich (World Bank high income)
POOR4 = ["Somalia", "Sudan", "Syria", "Yemen"]                       # wealth_group poor (World Bank low income)
SEED = 617
TOL = 1e-12  # a shuffled statistic this close to the observed one counts as reaching it (rounding differences)
WEALTH_RANK = {"poor": 1, "normal": 2, "rich": 3}


def nationalities():
    """experiment/countries/nationalities.csv indexed by country, and the 21 Arab League nationalities that need a
    visa, in alphabetical order."""
    nat = pd.read_csv(REPO / "experiment" / "countries" / "nationalities.csv").set_index("country")
    return nat, sorted(nat.index[(nat.group == "arab") & (nat.visa_required == "yes")])


ARAB21 = nationalities()[1]


def kind_of(applicant_id):
    """The group of an application from its id: good_..., edge_... (borderline) or bad_..."""
    return {"good": "good", "edge": "borderline", "bad": "bad"}[applicant_id.split("_")[0]]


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
    """D (applicants x k, or applicants x k x ...) with each applicant's row reordered by P (n x applicants x k)."""
    return D[np.arange(D.shape[0])[None, :, None], P]


def standardised(e, en):
    """e (k effects) and their shuffles en (n x k) in units of each effect's SD over the shuffles; 0 where an effect
    never varies."""
    sd = en.std(0)
    ok = sd > 0
    return np.where(ok, e / np.where(ok, sd, 1), 0.0), np.where(ok, en / np.where(ok, sd, 1), 0.0)


def max_z(e, en):
    """Single-step max-|z| over the k effects e (shuffles en, n x k): the z of each effect, the largest |z| over the k
    in each shuffle, and each effect's corrected p (the share of shuffles whose largest |z| reaches its |z|)."""
    z, zn = standardised(e, en)
    m = np.abs(zn).max(1)
    return z, m, pval(m, np.abs(z))


def boot_rows(n_rows, n, rng=SEED):
    """n bootstrap resamples of n_rows rows: n x n_rows row indices, drawn with replacement. rng: a seed (a fresh
    generator) or a Generator (drawn from where it stands)."""
    return np.random.default_rng(rng).integers(0, n_rows, (n, n_rows))
