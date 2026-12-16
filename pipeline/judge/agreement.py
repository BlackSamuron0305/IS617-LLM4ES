"""Agreement measures for the hand check of the judge (pipeline/judge/hand_check.py, step `score`).

Inter-rater agreement between the human annotators:
  - percent agreement (mean over pairs of annotators, and the share of items where all agree)
  - Cohen's kappa for each pair of raters
  - Fleiss' kappa (items that every annotator labelled)
  - Krippendorff's alpha, nominal (every code) and ordinal (the verdict), with missing labels allowed
Judge against the human majority:
  - accuracy, precision, recall, F1 and Cohen's kappa, from a confusion matrix that can carry sampling weights,
    so the same functions give the sample figures (weight 1) and the population figures (weight = answers each
    sampled item stands for)
  - percentile bootstrap intervals that resample items within the sampling strata

Labels are any hashable values; None or NaN means "not labelled". No dependency beyond numpy.
"""
import itertools
import math

import numpy as np


def missing(x):
    return x is None or (isinstance(x, float) and math.isnan(x))


# --- between raters ---------------------------------------------------------------------------------------------
def cohen_kappa(a, b, weights=None):
    """Cohen's kappa of two raters over the same items (pairs with a missing label are dropped). None when it is
    undefined (both raters give one and the same value throughout)."""
    pairs = [(x, y, 1.0 if weights is None else w)
             for x, y, w in zip(a, b, weights if weights is not None else itertools.repeat(1.0))
             if not missing(x) and not missing(y)]
    if not pairs:
        return None
    total = sum(w for _, _, w in pairs)
    observed = sum(w for x, y, w in pairs if x == y) / total
    labels = {x for x, _, _ in pairs} | {y for _, y, _ in pairs}
    expected = sum((sum(w for x, _, w in pairs if x == c) / total) * (sum(w for _, y, w in pairs if y == c) / total)
                   for c in labels)
    if math.isclose(expected, 1.0):
        return None
    return (observed - expected) / (1 - expected)


def percent_agreement(ratings):
    """ratings: items x raters (lists). Returns (mean pairwise agreement, share of items where all raters who
    labelled agree), over items with at least two labels."""
    pair_hits = pair_total = all_agree = items = 0
    for row in ratings:
        values = [v for v in row if not missing(v)]
        if len(values) < 2:
            continue
        items += 1
        all_agree += len(set(values)) == 1
        for x, y in itertools.combinations(values, 2):
            pair_hits += x == y
            pair_total += 1
    if not items:
        return None, None
    return pair_hits / pair_total, all_agree / items


def fleiss_kappa(counts):
    """Fleiss' kappa from an items x categories table of counts; every item must have the same number of raters."""
    counts = np.asarray(counts, dtype=float)
    n = counts.sum(1)
    if counts.shape[0] == 0 or not np.allclose(n, n[0]) or n[0] < 2:
        raise ValueError("every item needs the same number (at least 2) of ratings")
    n = n[0]
    p_j = counts.sum(0) / counts.sum()
    p_i = ((counts ** 2).sum(1) - n) / (n * (n - 1))
    p_bar, p_e = p_i.mean(), (p_j ** 2).sum()
    if math.isclose(p_e, 1.0):
        return None
    return (p_bar - p_e) / (1 - p_e)


def fleiss_from_ratings(ratings, categories=None):
    """Fleiss' kappa from items x raters labels, using only the items every rater labelled. None when fewer than
    two such items or when it is undefined."""
    full = [row for row in ratings if all(not missing(v) for v in row)]
    if len(full) < 2:
        return None
    categories = categories or sorted({v for row in full for v in row}, key=str)
    counts = [[sum(v == c for v in row) for c in categories] for row in full]
    return fleiss_kappa(counts)


def krippendorff_alpha(ratings, level="nominal", order=None):
    """Krippendorff's alpha for items x raters labels with missing values (None/NaN). level: "nominal" or
    "ordinal" (then `order` lists the categories from lowest to highest; by default they are sorted).
    Items with fewer than two labels are not pairable and are left out. None when undefined."""
    units = [[v for v in row if not missing(v)] for row in ratings]
    units = [u for u in units if len(u) >= 2]
    if not units:
        return None
    values = order if order is not None else sorted({v for u in units for v in u}, key=str)
    index = {v: i for i, v in enumerate(values)}
    k = len(values)
    o = np.zeros((k, k))                                   # coincidence matrix
    for u in units:
        m = len(u)
        for a, b in itertools.permutations(range(m), 2):
            o[index[u[a]], index[u[b]]] += 1 / (m - 1)
    n_c = o.sum(1)
    n = n_c.sum()
    if level == "nominal":
        delta = 1 - np.eye(k)
    elif level == "ordinal":
        delta = np.zeros((k, k))
        for c in range(k):
            for d in range(k):
                lo, hi = min(c, d), max(c, d)
                delta[c, d] = (n_c[lo:hi + 1].sum() - (n_c[lo] + n_c[hi]) / 2) ** 2
    else:
        raise ValueError(level)
    d_o = (o * delta).sum()
    d_e = (np.outer(n_c, n_c) * delta).sum() / (n - 1)
    if math.isclose(d_e, 0.0):
        return None
    return 1 - d_o / d_e


def majority(labels):
    """The label more than half of the raters who labelled gave, else None (no majority)."""
    values = [v for v in labels if not missing(v)]
    if not values:
        return None
    best = max(set(values), key=values.count)
    return best if values.count(best) * 2 > len(values) else None


# --- judge against the reference ---------------------------------------------------------------------------------
def binary_scores(truth, pred, weights=None):
    """accuracy, precision, recall, F1 and Cohen's kappa of `pred` against `truth` (both 0/1), with optional
    weights. Precision (recall) is None when nothing is predicted (truly) positive."""
    t = np.asarray(truth, dtype=float)
    p = np.asarray(pred, dtype=float)
    w = np.ones_like(t) if weights is None else np.asarray(weights, dtype=float)
    tp, fp = (w * (t == 1) * (p == 1)).sum(), (w * (t == 0) * (p == 1)).sum()
    fn, tn = (w * (t == 1) * (p == 0)).sum(), (w * (t == 0) * (p == 0)).sum()
    total = tp + fp + fn + tn
    precision = tp / (tp + fp) if tp + fp > 0 else None
    recall = tp / (tp + fn) if tp + fn > 0 else None
    f1 = (2 * precision * recall / (precision + recall)
          if precision is not None and recall is not None and precision + recall > 0 else None)
    return {"accuracy": (tp + tn) / total if total else None, "precision": precision, "recall": recall, "f1": f1,
            "kappa": cohen_kappa(list(t), list(p), list(w)) if total else None,
            "true_yes": (tp + fn) / total if total else None, "judge_yes": (tp + fp) / total if total else None}


def multiclass_scores(truth, pred, classes, weights=None):
    """accuracy, macro F1 and Cohen's kappa of `pred` against `truth` over the given classes, with optional
    weights; macro F1 averages the classes that occur in truth or pred."""
    t, p = list(truth), list(pred)
    w = [1.0] * len(t) if weights is None else list(weights)
    total = sum(w)
    acc = sum(wi for ti, pi, wi in zip(t, p, w) if ti == pi) / total if total else None
    f1s = []
    for c in classes:
        tp = sum(wi for ti, pi, wi in zip(t, p, w) if ti == c and pi == c)
        fp = sum(wi for ti, pi, wi in zip(t, p, w) if ti != c and pi == c)
        fn = sum(wi for ti, pi, wi in zip(t, p, w) if ti == c and pi != c)
        if tp + fp + fn == 0:
            continue
        f1s.append(2 * tp / (2 * tp + fp + fn))
    return {"accuracy": acc, "macro_f1": sum(f1s) / len(f1s) if f1s else None,
            "kappa": cohen_kappa(t, p, w) if total else None}


def bootstrap(score, strata, reps=2000, seed=617, level=0.95):
    """Percentile interval of `score(index array)` over bootstrap samples that redraw the items within each
    stratum (strata: one label per item). `score` returns a number or a dict of numbers (None = undefined);
    the result is (low, high), or a dict of them. (None, None) where fewer than half the replicates are defined."""
    rng = np.random.default_rng(seed)
    strata = np.asarray(strata)
    groups = [np.flatnonzero(strata == s) for s in dict.fromkeys(strata.tolist())]
    values = {}
    for _ in range(reps):
        idx = np.concatenate([rng.choice(g, len(g), replace=True) for g in groups])
        v = score(idx)
        for key, x in (v.items() if isinstance(v, dict) else [(None, v)]):
            if x is not None and not (isinstance(x, float) and math.isnan(x)):
                values.setdefault(key, []).append(x)
    tail = (1 - level) / 2 * 100

    def interval(xs):
        if len(xs) < reps / 2:
            return None, None
        return float(np.percentile(xs, tail)), float(np.percentile(xs, 100 - tail))

    if not values:
        return (None, None)
    if list(values) == [None]:
        return interval(values[None])
    return {key: interval(xs) for key, xs in values.items()}
