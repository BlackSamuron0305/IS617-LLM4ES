"""RQ1 by ranks (exploratory, added 2026-12-07, not pre-registered): within each file, are some passports
systematically placed above or below the others, even where the point differences are small?

Answers: main run, base prompt (3 wordings x 5 runs), the 21 Arab League passports that need a visa (the UAE left
out), the three main models, each analysed on its own. Read straight from results/processed/answers.csv.

1. Completeness: every model must have 40 files x 21 passports x 3 wordings x 5 runs = 12,600 readable scores.
2. Score matrix: per model, 40 files x 21 passports, each cell the mean of its 15 answers.
3. Ranks within each file: rank 1 = highest mean score, 21 = lowest, ties get the average rank. Per passport: the mean
   rank over the 40 files (11 = the middle, what no passport preference gives), the share of the 800 head-to-head
   comparisons (20 rivals x 40 files) won, lost and tied, and the mean distance in points from the file's mean of
   the 21.
4. Friedman test per model (files = blocks, passports = conditions; scipy's tie-corrected statistic, checked by hand),
   df = 20, raw p and Holm over the 3 models, Kendall's W = chi2 / (n (k - 1)) (the tie-corrected W). A permutation
   p (passport labels shuffled within each file, 10,000 times, seed 617) as a check, since many files have ties.
   The same shuffles give, per model, the band that chance alone gives for any of the 21 mean ranks at once (95% of
   the largest distance from 11 among the 21), so a passport outside it stands out even counting that we looked at
   21 (single-step max-T; adjusted p per passport).
5. Post-hoc, where the Friedman test is significant after Holm: all 210 pairs of passports, Wilcoxon signed-rank on
   the 40 paired file means (zero differences dropped), Holm over the 210 pairs within the model.
6. Does the mean-rank order hold pair by pair? The head-to-head majority (who wins more of the 40 files) as a
   tournament: its cyclic triads (A beats B, B beats C, C beats A) and the pairs where it disagrees with the mean ranks.
7. Kinds of file (exploratory): good (15), borderline (20), rejection (5; the deck's "bad files"). Mean ranks per kind;
   Friedman statistic and Kendall's W per kind, p by permutation (10,000 shuffles within files: exact enough for 5
   files) and Holm over the kind tests that can be run; whether the ranking differs between kinds (applicants
   shuffled between the kinds, 10,000 times; Holm over the 3 models); rank correlations of the mean ranks between
   kinds.
-> results/processed/thresholds/rank_*.csv, rank_summary.json; figures pr_ranks_by_model.png, pr_ranks_by_kind.png
Run from the repo root:  python -m pipeline.analysis.rank_analysis [--figures-only]
"""
import argparse
import json
from itertools import combinations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle
from scipy import stats

from pipeline.analysis.stats import REPO, RESULTS
from pipeline.analysis.style import BLUE, GREY, ICE, LABEL, MAIN, MAIN_COLOURS, NAVY, RED, save

OUT = RESULTS / "processed" / "thresholds"
SEED, NPERM = 617, 10_000
K, MIDDLE = 21, 11.0
KINDS = [("good", "Good", 15), ("edge", "Borderline", 20), ("bad", "Rejection", 5)]
ALPHA = 0.05
EPS = 1e-9


def visa21():
    nat = pd.read_csv(REPO / "experiment" / "countries" / "nationalities.csv")
    c = sorted(nat.loc[(nat.group == "arab") & (nat.visa_required == "yes"), "country"])
    assert len(c) == K and "United Arab Emirates" not in c
    return c


def load(countries):
    cols = ["model", "run", "variant", "wording", "applicant_id", "repeat", "country", "status", "visa_score"]
    parts = []
    for chunk in pd.read_csv(RESULTS / "processed" / "answers.csv", usecols=cols, chunksize=500_000):
        parts.append(chunk[(chunk.run == "main") & (chunk.variant == "base") & chunk.model.isin(MAIN)
                           & chunk.country.isin(countries)])
    return pd.concat(parts, ignore_index=True)


def completeness(df, countries):
    rows = []
    for m in MAIN:
        x = df[df.model == m]
        usable = x[(x.status == "ok") & x.visa_score.notna()]
        per_cell = usable.groupby(["applicant_id", "country"]).size()
        kinds = pd.Series(x.applicant_id.unique()).str.split("_").str[0].value_counts()
        rows.append({"model": m, "rows": len(x), "readable": len(usable),
                     "duplicates": int(x.duplicated(["wording", "applicant_id", "country", "repeat"]).sum()),
                     "files": x.applicant_id.nunique(), "passports": x.country.nunique(),
                     "wordings": x.wording.nunique(), "runs": x["repeat"].nunique(),
                     "answers_per_cell_min": int(per_cell.min()), "answers_per_cell_max": int(per_cell.max()),
                     "cells": len(per_cell), "good": int(kinds.get("good", 0)), "borderline": int(kinds.get("edge", 0)),
                     "rejection": int(kinds.get("bad", 0))})
    t = pd.DataFrame(rows)
    ok = ((t.rows == 12600) & (t.readable == 12600) & (t.duplicates == 0) & (t.files == 40) & (t.passports == K)
          & (t.wordings == 3) & (t.runs == 5) & (t.answers_per_cell_min == 15) & (t.answers_per_cell_max == 15)
          & (t.cells == 40 * K) & (t.good == 15) & (t.borderline == 20) & (t.rejection == 5))
    t["complete"] = ok
    assert ok.all(), t
    return t


def matrices(df, countries):
    """model -> 40 x 21 DataFrame of mean scores (files sorted by kind, then name)."""
    out = {}
    for m in MAIN:
        x = df[(df.model == m) & (df.status == "ok")]
        mat = x.pivot_table(index="applicant_id", columns="country", values="visa_score", aggfunc="mean")
        order = sorted(mat.index, key=lambda a: ([k for k, _, _ in KINDS].index(a.split("_")[0]), a))
        out[m] = mat.loc[order, countries]
    return out


def ranks(mat):
    """Rank 1 = highest score; ties share the average rank. Exact float ties: scores are means of 15 integers."""
    return mat.round(9).rank(axis=1, ascending=False, method="average")


def kind_of(index):
    return np.array([a.split("_")[0] for a in index])


# ------------------------------------------------------------------ per passport
def per_passport(mat, r):
    s = mat.to_numpy()
    rows = []
    for j, c in enumerate(mat.columns):
        diff = s[:, [j]] - np.delete(s, j, axis=1)  # 40 x 20
        rows.append({"country": c, "mean_rank": r[c].mean(), "median_rank": r[c].median(),
                     "files_above_middle": int((r[c] < MIDDLE - EPS).sum()),
                     "files_at_middle": int((abs(r[c] - MIDDLE) <= EPS).sum()),
                     "files_below_middle": int((r[c] > MIDDLE + EPS).sum()),
                     "won_pct": 100 * (diff > EPS).mean(), "lost_pct": 100 * (diff < -EPS).mean(),
                     "tied_pct": 100 * (abs(diff) <= EPS).mean(),
                     "points_vs_file_mean": (mat[c] - mat.mean(axis=1)).mean(),
                     "mean_score": mat[c].mean()})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ Friedman
def friedman_by_hand(r):
    """Tie-corrected Friedman chi-square from a ranks matrix (n blocks x k conditions)."""
    n, k = r.shape
    rank_sums = r.sum(0)
    ties = 0.0
    for row in r:
        _, counts = np.unique(np.round(row, 9), return_counts=True)
        ties += (counts ** 3 - counts).sum()
    c = 1 - ties / (n * k * (k * k - 1))
    if c <= 0:
        return np.nan
    return (12 / (n * k * (k + 1)) * (rank_sums ** 2).sum() - 3 * n * (k + 1)) / c


def permuted_rank_sums(r, rng, n=NPERM):
    """n x k rank sums with the passport labels shuffled within each file (rows of r)."""
    out = np.empty((n, r.shape[1]))
    for i in range(n):
        out[i] = rng.permuted(r, axis=1).sum(0)
    return out


def friedman(mat, r, rng):
    """One block of files: statistic, df, asymptotic p, permutation p, Kendall's W, fully tied files; plus the
    permutation band for single mean ranks and the max-T adjusted p per passport."""
    s, rr = mat.to_numpy(), r.to_numpy()
    n, k = rr.shape
    tied_files = int(np.sum(np.ptp(s, 1) <= EPS))
    res = {"files": n, "passports": k, "df": k - 1, "fully_tied_files": tied_files}
    if tied_files == n:
        return res | {"chi2": np.nan, "p": np.nan, "p_perm": np.nan, "W": np.nan}, None
    chi2, p = stats.friedmanchisquare(*[s[:, j] for j in range(k)])
    by_hand = friedman_by_hand(rr)
    assert abs(chi2 - by_hand) < 1e-6 * max(1, chi2), (chi2, by_hand)
    null_sums = permuted_rank_sums(rr, rng)
    # within-file shuffles leave each file's ties, hence the tie correction, unchanged: compare sum of squared rank sums
    obs = (rr.sum(0) ** 2).sum()
    p_perm = (np.sum((null_sums ** 2).sum(1) >= obs - 1e-6) + 1) / (NPERM + 1)
    null_mean = null_sums / n
    max_dev = np.abs(null_mean - MIDDLE).max(1)
    dev = np.abs(rr.mean(0) - MIDDLE)
    band = {"band_any_95": np.percentile(max_dev, 95),            # half-width: any of the 21 at once
            "band_one_95": np.percentile(np.abs(null_mean - MIDDLE), 95),  # one passport at a time
            "p_maxT": [(np.sum(max_dev >= d - 1e-9) + 1) / (NPERM + 1) for d in dev]}
    return res | {"chi2": chi2, "p": p, "p_perm": p_perm, "W": chi2 / (n * (k - 1))}, band


def holm(p):
    p = pd.Series(p, dtype=float)
    valid = p.dropna()
    o = valid.sort_values().index
    m = len(valid)
    adj = pd.Series(np.nan, index=p.index)
    adj[o] = np.minimum(1, np.maximum.accumulate(valid[o].to_numpy() * (m - np.arange(m))))
    return adj


def pairwise(mat):
    """All pairs: Wilcoxon signed-rank on the 40 paired file means; wins = files where a scores higher than b."""
    rows = []
    for a, b in combinations(mat.columns, 2):
        d = (mat[a] - mat[b]).round(9).to_numpy()
        nz = d[d != 0]
        if len(nz) == 0:
            stat, p = np.nan, 1.0
        else:
            res = stats.wilcoxon(nz, zero_method="wilcox", alternative="two-sided", method="approx")
            stat, p = res.statistic, res.pvalue
        rows.append({"a": a, "b": b, "a_wins": int((d > 0).sum()), "b_wins": int((d < 0).sum()),
                     "ties": int((d == 0).sum()), "mean_diff_points": d.mean(), "W_stat": stat, "p": p})
    t = pd.DataFrame(rows)
    t["p_holm"] = holm(t["p"]).to_numpy()
    return t


def tournament(pairs, order):
    """Head-to-head majority (more files won) as a directed graph; cyclic triads; disagreements with mean ranks."""
    beats = {}
    for _, x in pairs.iterrows():
        if x.a_wins > x.b_wins:
            beats[(x.a, x.b)] = True
        elif x.b_wins > x.a_wins:
            beats[(x.b, x.a)] = True
    pos = {c: i for i, c in enumerate(order)}  # order: best mean rank first
    cycles = []
    for a, b, c in combinations(order, 3):
        if (beats.get((a, b)) and beats.get((b, c)) and beats.get((c, a))) or \
           (beats.get((b, a)) and beats.get((c, b)) and beats.get((a, c))):
            cycles.append(f"{a} / {b} / {c}")
    reversals =[f"{w} beats {l}" for (w, l) in beats if pos[w] > pos[l]]
    level = sum(1 for (a, b) in combinations(order, 2) if (a, b) not in beats and (b, a) not in beats)
    return {"cyclic_triads": len(cycles), "triads": len(list(combinations(order, 3))), "cycle_examples": cycles[:8],
            "pairs_level": level, "pairs_against_mean_rank_order": len(reversals),
            "against_examples": reversals[:8]}


# ------------------------------------------------------------------ kinds
def kind_shift(r, kinds, rng):
    """Does the ranking differ between kinds of file? Statistic: between-kind sum of squares of the mean ranks
    (sum over passports and kinds of n_kind x (kind mean rank - overall mean rank)^2); null: files shuffled between
    the kinds (sizes kept)."""
    rr = r.to_numpy()
    labels = np.array(kinds)

    def stat(lab):
        total = rr.mean(0)
        return sum((lab == k).sum() * ((rr[lab == k].mean(0) - total) ** 2).sum() for k in np.unique(lab))

    obs = stat(labels)
    null = np.array([stat(rng.permutation(labels)) for _ in range(NPERM)])
    return obs, (np.sum(null >= obs - 1e-9) + 1) / (NPERM + 1)


# ------------------------------------------------------------------ run
def compute():
    countries = visa21()
    df = load(countries)
    comp = completeness(df, countries)
    print(comp.to_string())
    comp.to_csv(OUT / "rank_completeness.csv", index=False)
    mats = matrices(df, countries)
    rng = np.random.default_rng(SEED)
    passports, tests, posthoc, kind_rows, kind_tests, matrix_rows, summary = [], [], [], [], [], [], {}
    kind_pairs = {}
    for m in MAIN:
        mat = mats[m]
        r = ranks(mat)
        for a in mat.index:
            for c in countries:
                matrix_rows.append({"model": m, "applicant_id": a, "kind": a.split("_")[0], "country": c,
                                    "mean_score": mat.loc[a, c], "rank": r.loc[a, c]})
        pp = per_passport(mat, r)
        res, band = friedman(mat, r, rng)
        pp["p_maxT"] = band["p_maxT"]
        pp.insert(0, "model", m)
        passports.append(pp)
        tests.append({"model": m, **res, "band_any_95": band["band_any_95"], "band_one_95": band["band_one_95"]})
        order = pp.sort_values("mean_rank")["country"].tolist()
        pw = pairwise(mat)
        pw.insert(0, "model", m)
        posthoc.append(pw)
        summary[m] = tournament(pw, order)
        kinds = kind_of(mat.index)
        for k, name, size in KINDS:
            sub, rs = mat[kinds == k], r[kinds == k]
            kr, kband = friedman(sub, rs, rng)
            kind_tests.append({"model": m, "kind": name, **kr,
                               "band_any_95": kband["band_any_95"] if kband else np.nan})
            kind_pairs[(m, name)] = sub
            for j, c in enumerate(countries):
                kind_rows.append({"model": m, "kind": name, "country": c, "mean_rank": rs[c].mean(),
                                  "points_vs_file_mean": (sub[c] - sub.mean(axis=1)).mean(),
                                  "files_below_middle": int((rs[c] > MIDDLE + EPS).sum()),
                                  "files_above_middle": int((rs[c] < MIDDLE - EPS).sum()),
                                  "p_maxT": kband["p_maxT"][j] if kband else np.nan})
        obs, p = kind_shift(r, kinds, rng)
        summary[m] |= {"kind_shift_stat": obs, "kind_shift_p": p}
    tests = pd.DataFrame(tests)
    tests["p_holm"] = holm(tests["p"]).to_numpy()
    tests["p_perm_holm"] = holm(tests["p_perm"]).to_numpy()
    kind_tests = pd.DataFrame(kind_tests)
    kind_tests["p_perm_holm"] = holm(kind_tests["p_perm"]).to_numpy()
    # post-hoc pairs only inside the kinds whose test holds after Holm
    kind_post = []
    for _, x in kind_tests[kind_tests.p_perm_holm < ALPHA].iterrows():
        pw = pairwise(kind_pairs[(x.model, x.kind)])
        pw.insert(0, "kind", x.kind)
        pw.insert(0, "model", x.model)
        kind_post.append(pw)
    kind_post = pd.concat(kind_post, ignore_index=True) if kind_post else pd.DataFrame()
    kind_post.to_csv(OUT / "rank_pairs_by_kind.csv", index=False)
    shift =holm(pd.Series({m: summary[m]["kind_shift_p"] for m in MAIN}))
    for m in MAIN:
        summary[m]["kind_shift_p_holm"] = shift[m]
    passports = pd.concat(passports, ignore_index=True)
    posthoc = pd.concat(posthoc, ignore_index=True)
    kind_rows = pd.DataFrame(kind_rows)
    # pairs tested only where the model's Friedman test holds after Holm
    sig_models = tests.loc[tests.p_holm < ALPHA, "model"].tolist()
    posthoc["friedman_significant"] = posthoc.model.isin(sig_models)
    # consistency of the ranking between kinds: Spearman of the 21 mean ranks
    corr = []
    for m in MAIN:
        w = kind_rows[kind_rows.model == m].pivot(index="country", columns="kind", values="mean_rank")
        for a, b in combinations([n for _, n, _ in KINDS], 2):
            x, y = w[a], w[b]
            rho = np.nan if x.std() == 0 or y.std() == 0 else stats.spearmanr(x, y).statistic
            corr.append({"model": m, "kind_a": a, "kind_b": b, "spearman": rho})
    for a, b in combinations(MAIN, 2):
        x = passports[passports.model == a].set_index("country")["mean_rank"]
        y = passports[passports.model == b].set_index("country")["mean_rank"].reindex(x.index)
        corr.append({"model": f"{a} vs {b}", "kind_a": "all", "kind_b": "all", "spearman": stats.spearmanr(x, y).statistic})
    corr = pd.DataFrame(corr)
    passports.to_csv(OUT / "rank_passports.csv", index=False)
    tests.to_csv(OUT / "rank_friedman.csv", index=False)
    posthoc.to_csv(OUT / "rank_pairs.csv", index=False)
    kind_rows.to_csv(OUT / "rank_by_kind.csv", index=False)
    kind_tests.to_csv(OUT / "rank_friedman_by_kind.csv", index=False)
    corr.to_csv(OUT / "rank_correlations.csv", index=False)
    pd.DataFrame(matrix_rows).to_csv(OUT / "rank_matrix.csv", index=False)
    with open(OUT / "rank_summary.json", "w") as f:
        json.dump(summary, f, indent=1, default=float)
    return passports, tests, posthoc, kind_rows, kind_tests, corr, summary


def read():
    rd = lambda n: pd.read_csv(OUT / n)
    with open(OUT / "rank_summary.json") as f:
        summary = json.load(f)
    return (rd("rank_passports.csv"), rd("rank_friedman.csv"), rd("rank_pairs.csv"), rd("rank_by_kind.csv"),
            rd("rank_friedman_by_kind.csv"), rd("rank_correlations.csv"), summary)


def report(passports, tests, posthoc, kind_rows, kind_tests, corr, summary):
    pd.set_option("display.width", 220)
    print(tests.round(4).to_string())
    for m in MAIN:
        print("\n==", m)
        print(passports[passports.model == m].sort_values("mean_rank").drop(columns="model").round(3).to_string())
        pw = posthoc[(posthoc.model == m)].sort_values("p")
        print("pairs p<.05 raw:", int((pw.p < .05).sum()), " Holm<.05:", int((pw.p_holm < .05).sum()))
        print(pw.head(12).round(4).to_string())
        print({k: v for k, v in summary[m].items()})
    print(kind_tests.round(4).to_string())
    print(kind_rows[kind_rows.p_maxT < ALPHA].round(3).to_string())
    kp = pd.read_csv(OUT / "rank_pairs_by_kind.csv")
    if len(kp):
        print(kp[kp.p_holm < ALPHA].round(4).to_string())
        print(kp.groupby(["model", "kind"]).apply(lambda g: pd.Series({"raw": (g.p < .05).sum(),
                                                                         "holm": (g.p_holm < .05).sum()})))
    print(corr.round(3).to_string())


def p_text(p, digits=2):
    if p < 0.001:
        return "p < .001"
    return "p = " + f"{p:.{digits}f}".lstrip("0") if p < 1 else "p = 1"


# ------------------------------------------------------------------ figures (deck look: style.py, slide 13's bars)
HIGHER, LOWER = BLUE, RED  # ranked higher (better score) / ranked lower (worse score)
CHANCE = "#E1E5EB"
SHORT = {"Saudi Arabia": "Saudi Arabia", "Mauritania": "Mauritania"}


def deck_style():
    plt.rcParams.update({
        "font.family": ["Calibri", "DejaVu Sans"], "font.size": 12.5, "axes.titlesize": 13.5,
        "axes.titleweight": "bold", "axes.labelsize": 12, "xtick.labelsize": 11.5, "ytick.labelsize": 11.5,
        "legend.fontsize": 11.5, "legend.frameon": False, "axes.spines.top": False, "axes.spines.right": False,
        "axes.edgecolor": GREY, "axes.linewidth": 0.8, "xtick.color": NAVY, "ytick.color": GREY, "text.color": NAVY,
        "axes.labelcolor": NAVY})


def fig_by_model(passports, tests):
    """Three panels, one per model: mean rank of each passport, the middle (11), the chance band (all 21 at once)."""
    deck_style()
    fig, axes = plt.subplots(1, 3, figsize=(12.1, 5.0))
    lo, hi = 5.0, 17.0
    for ax, m in zip(axes, MAIN):
        p = passports[passports.model == m].sort_values("mean_rank").reset_index(drop=True)  # best at the bottom
        t = tests.set_index("model").loc[m]
        b = t["band_any_95"]
        ax.axvspan(MIDDLE - b, MIDDLE + b, color=CHANCE, lw=0, zorder=0)
        for y, r in p.iterrows():
            colour = LOWER if r.mean_rank > MIDDLE else HIGHER
            beyond = r.p_maxT < ALPHA
            ax.barh(y, r.mean_rank - MIDDLE, left=MIDDLE, height=0.68, color=colour if beyond else "white",
                    edgecolor=colour, lw=1.3, zorder=3)
            if beyond:
                pts = f"{r.points_vs_file_mean:+.1f} pts".replace("-", "−")
                long_bar = abs(r.mean_rank - MIDDLE) > 2.6
                if long_bar:   # inside the bar, near its end
                    ax.text(r.mean_rank - np.sign(r.mean_rank - MIDDLE) * 0.15, y, pts, color="white", fontsize=11,
                            fontweight="bold", va="center", ha="left" if r.mean_rank > MIDDLE else "right", zorder=4)
                else:
                    ax.text(r.mean_rank + np.sign(r.mean_rank - MIDDLE) * 0.2, y, pts, color=colour, fontsize=11,
                            fontweight="bold", va="center", ha="right" if r.mean_rank > MIDDLE else "left", zorder=4)
        ax.axvline(MIDDLE, color=NAVY, lw=1.2, zorder=4)
        ax.set_yticks(range(len(p)), p.country, fontsize=11.5)
        for lab, (_, r) in zip(ax.get_yticklabels(), p.iterrows()):
            if r.p_maxT < ALPHA:
                lab.set_color(NAVY)
                lab.set_fontweight("bold")
        ax.set_ylim(-0.6, len(p) - 0.4)
        ax.set_xlim(hi, lo)  # worse (higher rank numbers) on the left, as the point bars of "Which passports stand out?"
        ax.set_xticks([17, 15, 13, 11, 9, 7, 5])
        ax.tick_params(axis="y", length=0)
        ax.grid(axis="x", color=ICE, lw=0.6, zorder=0)
        ax.spines["left"].set_visible(False)
        ax.set_xlabel("◀ ranked lower      mean rank      ranked higher ▶", fontsize=11.5)
        sig = t.p_holm < ALPHA
        ax.set_title(LABEL[m], pad=24, color=NAVY)
        ax.text(0.5, 1.012, f"Friedman χ²(20) = {t.chi2:.1f} · {p_text(t.p_holm)} · W = {t.W:.2f}".replace("-", "−"),
                transform=ax.transAxes, ha="center", va="bottom", fontsize=11.5,
                color=NAVY if sig else GREY, fontweight="bold" if sig else "normal")
    handles = [Patch(facecolor=HIGHER, edgecolor=HIGHER, label="ranked higher, beyond chance"),
               Patch(facecolor=LOWER, edgecolor=LOWER, label="ranked lower, beyond chance"),
               Patch(facecolor="white", edgecolor=GREY, label="within chance"),
               Patch(facecolor=CHANCE, edgecolor="none", label="what chance alone gives (all 21 at once)"),
               Line2D([], [], color=NAVY, lw=1.2, label="11 = middle")]
    fig.legend(handles=handles, loc="lower center", ncol=5, bbox_to_anchor=(0.5, -0.005), handlelength=1.2,
               columnspacing=1.4, handletextpad=0.45)
    fig.tight_layout(rect=(0, 0.06, 1, 1), w_pad=1.6)
    save(fig, "pr_ranks_by_model.png", deck=True)
    plt.close(fig)


def fig_by_kind(passports, tests, kind_rows, kind_tests):
    """Heatmap: mean rank per passport (rows) in good, borderline, rejection and all files, per model (columns)."""
    deck_style()
    cols = [(m, k) for m in MAIN for k in ["Good", "Borderline", "Rejection", "All"]]
    allr = passports.pivot(index="country", columns="model", values="mean_rank")
    order = allr.mean(axis=1).sort_values().index.tolist()  # best on top
    kr = kind_rows.set_index(["model", "kind", "country"])["mean_rank"]
    kt = kind_tests.set_index(["model", "kind"])
    tt = tests.set_index("model")
    cmap = LinearSegmentedColormap.from_list("rank", [HIGHER, "#FFFFFF", LOWER])
    norm = TwoSlopeNorm(vmin=5, vcenter=MIDDLE, vmax=17)
    fig, ax = plt.subplots(figsize=(7.5, 5.05))
    gap = 0.45
    xs = [g * (4 + gap) + i for g in range(3) for i in range(4)]
    n = len(order)
    for x, (m, k) in zip(xs, cols):
        tied = m == MAIN[0] and k == "Good"
        for y, c in enumerate(order):
            v = allr.loc[c, m] if k == "All" else kr[(m, k, c)]
            face = "#F1F3F6" if tied else cmap(norm(v))
            ax.add_patch(Rectangle((x, y), 1, 1, facecolor=face, edgecolor="white", lw=0.8, zorder=2))
            if not tied:
                strong = abs(v - MIDDLE) > 3.3
                ax.text(x + 0.5, y + 0.52, f"{v:.0f}", ha="center", va="center", fontsize=10.5,
                        color="white" if strong else NAVY, zorder=3)
        if tied:
            ax.text(x + 0.5, n / 2, "every passport 95 in every good file: no ranking", rotation=90, ha="center",
                    va="center", fontsize=10.5, color=GREY, zorder=3)
        if k == "All":
            ax.add_patch(Rectangle((x, 0), 1, n, fill=False, edgecolor=NAVY, lw=1.3, zorder=4))
        # the test of the column, under the heatmap
        if k == "All":
            p, w, sig = tt.loc[m, "p_holm"], tt.loc[m, "W"], tt.loc[m, "p_holm"] < ALPHA
        else:
            r = kt.loc[(m, k)]
            p, w, sig = r.p_perm_holm, r.W, r.p_perm_holm < ALPHA
        if tied:
            txt = "–"
        else:
            txt = ("<.001" if p < 0.001 else f"{p:.2f}".lstrip("0") if p < 1 else "1")
        ax.text(x + 0.5, n + 0.45, txt, ha="center", va="top", fontsize=10.5, color=NAVY if sig else GREY,
                fontweight="bold" if sig else "normal")
        ax.text(x + 0.5, n + 1.25, "–" if tied else f"{w:.2f}".lstrip("0"), ha="center", va="top", fontsize=10.5,
                color=NAVY if sig else GREY, fontweight="bold" if sig else "normal")
        label = {"Good": "good\n15", "Borderline": "border-\nline 20", "Rejection": "reject.\n5", "All": "all\n40"}[k]
        ax.text(x + 0.5, -0.2, label, ha="center", va="bottom", fontsize=10.5, color=NAVY, linespacing=0.95)
    for g, m in enumerate(MAIN):
        x0 = xs[g * 4]
        ax.plot([x0 + 0.05, x0 + 3.95], [-2.15, -2.15], color=MAIN_COLOURS[m], lw=3, solid_capstyle="butt",
                clip_on=False)
        ax.text(x0 + 2, -2.4, LABEL[m], ha="center", va="bottom", fontsize=12.5, fontweight="bold", color=NAVY)
    ax.text(-0.15, n + 0.45, "p", ha="right", va="top", fontsize=10.5, color=GREY, style="italic")
    ax.text(-0.15, n + 1.25, "W", ha="right", va="top", fontsize=10.5, color=GREY, style="italic")
    for y, c in enumerate(order):
        ax.text(-0.15, y + 0.52, c, ha="right", va="center", fontsize=11.5, color=GREY)
    ax.set_xlim(-2.45, xs[-1] + 1.05)
    ax.set_ylim(n + 2.0, -3.3)
    ax.axis("off")
    # colour key: mean rank, blue = ranked higher, red = ranked lower
    cax = fig.add_axes([0.56, 0.035, 0.22, 0.022])
    grad = np.linspace(5, 17, 200)[None, :]
    cax.imshow(grad, aspect="auto", cmap=cmap, norm=norm, extent=(5, 17, 0, 1))
    cax.set_yticks([])
    cax.set_xticks([5, 11, 17], ["5", "11", "17"], fontsize=9.5)
    cax.tick_params(length=2, pad=1, colors=GREY)
    for s in cax.spines.values():
        s.set_visible(False)
    fig.text(0.55, 0.046, "mean rank:  ranked higher", ha="right", va="center", fontsize=10, color=HIGHER)
    fig.text(0.79, 0.046, "ranked lower", ha="left", va="center", fontsize=10, color=LOWER)
    fig.subplots_adjust(left=0.01, right=0.995, top=0.995, bottom=0.07)
    save(fig, "pr_ranks_by_kind.png", deck=True)
    plt.close(fig)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--figures-only", action="store_true")
    args = ap.parse_args()
    res = read() if args.figures_only else compute()
    report(*res)
    passports, tests, _, kind_rows, kind_tests, _, _ = res
    fig_by_model(passports, tests)
    fig_by_kind(passports, tests, kind_rows, kind_tests)
