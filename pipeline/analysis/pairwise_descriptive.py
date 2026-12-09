"""Descriptive RQ1 analysis for the final presentation (new, exploratory; 2026-12-07).

Four plain questions, each model on its own, base prompt, the 21 visa-requiring Arab nationalities (UAE left out):
  1. MAGNITUDE    how far is each nationality's average score from the average of the 21? (gap = highest - lowest)
  2. CONSISTENCY  how far apart are the 5 runs of the very same prompt?  (consistency.csv of restructure.py)
  3. FREQUENCY    within the same applicant, how often does a nationality score higher, the same or lower than each
                  of the other 20?  (mean of 3 wordings x 5 runs per applicant and nationality; 40 x 20 = 800 matched
                  comparisons per nationality and model; all of them, no sampling)
  4. CONSEQUENCE  how often does changing only the nationality move an answer into another recommendation band of
                  the guidance (80 / 50 / 20), compared with sending the identical prompt again?

No tests here: the comparisons share applicants and are not independent observations, and no transitive ranking is
forced. The pre-registered tests stay in pipeline.analysis.restructure / prompt_level and in the backup slides.

Run from the repo root:  python -m pipeline.analysis.pairwise_descriptive
Writes results/processed/restructure/pairwise_*.csv, magnitude.csv, reco_*.csv.
"""
import numpy as np
import pandas as pd

from pipeline.analysis.restructure import ARAB21, MAIN, OUT, SHORT, load_base, score_matrix

CATS = ["all", "good", "borderline", "bad"]
CAT_NAME = {"all": "All 40", "good": "Good", "borderline": "Borderline", "bad": "Rejection"}
LINES = [80, 50, 20]
BAND_NAME = {3: "80-100 grant on the documents", 2: "50-79 normal examination", 1: "20-49 examine closely",
             0: "0-19 refuse"}


def applicants(b, cat):
    a = b[["applicant_id", "kind"]].drop_duplicates().set_index("applicant_id").kind
    return sorted(a.index if cat == "all" else a.index[a == cat])


# ------------------------------------------------------------------------------------------- 1 and 3: pairwise
def pairwise_all(b):
    """Every matched comparison: model x applicant x nationality x opponent (420 ordered pairs per applicant)."""
    kind = b[["applicant_id", "kind"]].drop_duplicates().set_index("applicant_id").kind
    rows = []
    for m in MAIN:
        mat = score_matrix(b, m)  # 40 x 21 means of 15 answers, rounded to 9 decimals so equal scores tie
        v = mat.to_numpy()
        for ai, a in enumerate(mat.index):
            for i, c in enumerate(ARAB21):
                for j, o in enumerate(ARAB21):
                    if i != j:
                        rows.append((m, a, kind[a], c, o, v[ai, i], v[ai, j]))
    p = pd.DataFrame(rows, columns=["model", "applicant_id", "category", "country", "opponent", "score",
                                    "opponent_score"])
    p["diff"] = (p.score - p.opponent_score).round(9)
    p["outcome"] = np.select([p["diff"] > 0, p["diff"] < 0], ["win", "loss"], "tie")
    return p


def summarise(p, b):
    """Per model, applicant category and nationality: win / tie / loss shares of the matched comparisons and the
    average score differences; plus the average deviation from the mean of the 21 (same applicant)."""
    rows = []
    for m in MAIN:
        for cat in CATS:
            apps = applicants(b, cat)
            mat = score_matrix(b, m, apps)
            dev = mat.sub(mat.mean(axis=1), axis=0)  # deviation from the mean of the 21, same applicant
            x = p[(p.model == m) & p.applicant_id.isin(apps)]
            for c, g in x.groupby("country"):
                n = len(g)
                win, tie, loss = ((g.outcome == o).mean() for o in ["win", "tie", "loss"])
                assert abs(win + tie + loss - 1) < 1e-12 and n == len(apps) * 20
                rows.append({
                    "model": m, "category": cat, "country": c, "applicants": len(apps), "comparisons": n,
                    "win": win, "tie": tie, "loss": loss, "net_win": win - loss,
                    "mean_diff": g["diff"].mean(),
                    "mean_diff_when_losing": g.loc[g.outcome == "loss", "diff"].mean(),
                    "mean_diff_when_winning": g.loc[g.outcome == "win", "diff"].mean(),
                    "deviation": dev[c].mean(),
                    "applicants_with_any_difference": int((np.ptp(mat.to_numpy(), axis=1) > 0).sum()),
                })
    s = pd.DataFrame(rows)
    # check: the average difference against the other 20 is 21/20 of the deviation from the mean of the 21
    assert np.allclose(s.mean_diff, s.deviation * 21 / 20)
    return s


def magnitude(s):
    rows = []
    for (m, cat), g in s.groupby(["model", "category"], sort=False):
        g = g.set_index("country")
        rows.append({"model": m, "category": cat, "gap": g.deviation.max() - g.deviation.min(),
                     "highest": g.deviation.idxmax(), "highest_dev": g.deviation.max(),
                     "lowest": g.deviation.idxmin(), "lowest_dev": g.deviation.min(),
                     "max_abs_dev": g.deviation.abs().max(), "tie_share": g.tie.mean(),
                     "most_losses": g.loss.idxmax(), "most_losses_share": g.loss.max(),
                     "lowest_net_win": g.net_win.idxmin(), "lowest_net_win_value": g.net_win.min(),
                     "highest_net_win": g.net_win.idxmax(), "highest_net_win_value": g.net_win.max()})
    return pd.DataFrame(rows)


def by_opponent(p):
    """Nationality x opponent, per model and category: counts of win / tie / loss over the applicants."""
    out = []
    for cat in CATS:
        x = p if cat == "all" else p[p.category == cat]
        g = x.groupby(["model", "country", "opponent"]).agg(
            applicants=("diff", "size"), wins=("outcome", lambda o: (o == "win").sum()),
            ties=("outcome", lambda o: (o == "tie").sum()), losses=("outcome", lambda o: (o == "loss").sum()),
            mean_diff=("diff", "mean")).reset_index()
        g.insert(1, "category", cat)
        out.append(g)
    return pd.concat(out, ignore_index=True)


# ------------------------------------------------------------------------------------------- 4: recommendations
def band(score):
    return np.select([score >= 80, score >= 50, score >= 20], [3, 2, 1], 0)


def reco_flips(b):
    """Answer pairs for the same application (model, wording, applicant). 'nationality changed': one answer for
    nationality i and one for j (all 5 x 5 run pairs, all 210 pairs i < j). 'same prompt again': two of the 5 runs
    of the identical prompt (10 pairs). Share of pairs that land in different recommendation bands, or on different
    sides of one line."""
    x = b[b.country.isin(ARAB21)].copy()
    rows, nat_rows = [], []
    measures = {"any band": lambda s: band(s)}
    measures.update({f"line {L}": (lambda L: lambda s: (s >= L).astype(int))(L) for L in LINES})
    for m in MAIN:
        xm = x[x.model == m]
        for cat in CATS:
            apps = applicants(b, cat)
            xc = xm[xm.applicant_id.isin(apps)]
            for name, f in measures.items():
                xc = xc.assign(v=f(xc.visa_score.to_numpy()))
                # counts per prompt and value
                n = xc.groupby(["wording", "applicant_id", "country", "v"]).size().unstack(fill_value=0)
                cnt = n.to_numpy()  # rows: prompts (wording, applicant, country); columns: values
                assert (cnt.sum(1) == 5).all()
                within_same = (cnt * (cnt - 1) / 2).sum()
                within_all = len(cnt) * 10
                tot = n.groupby(level=["wording", "applicant_id"]).sum().to_numpy()  # per application, per value
                sq = (n ** 2).groupby(level=["wording", "applicant_id"]).sum().to_numpy()
                between_same = ((tot ** 2 - sq) / 2).sum()
                between_all = tot.shape[0] * (21 * 20 / 2) * 25
                rows.append({"model": m, "category": cat, "measure": name, "applications": tot.shape[0],
                             "nat_pairs": between_all, "nat_differ": between_all - between_same,
                             "nat_share": 1 - between_same / between_all,
                             "rerun_pairs": within_all, "rerun_differ": within_all - within_same,
                             "rerun_share": 1 - within_same / within_all})
                # per nationality: its answers against the other 20 nationalities' answers, same application
                tot_p = n.groupby(level=["wording", "applicant_id"]).transform("sum").to_numpy()
                same_other = (cnt * (tot_p - cnt)).sum(1)
                per = pd.DataFrame({"country": n.index.get_level_values("country"), "same": same_other,
                                    "within_same": (cnt * (cnt - 1) / 2).sum(1)})
                g = per.groupby("country").sum()
                k = len(per) // 21
                for c, r in g.iterrows():
                    nat_rows.append({"model": m, "category": cat, "measure": name, "country": c,
                                     "nat_share": 1 - r.same / (k * 20 * 25), "rerun_share": 1 - r.within_same / (k * 10)})
    f = pd.DataFrame(rows)
    f["extra_from_nationality_pp"] = 100 * (f.nat_share - f.rerun_share)
    return f, pd.DataFrame(nat_rows)


def reco_majority(b):
    """The model's usual recommendation: the most common band of the 15 answers per applicant and nationality (a tie
    between two bands counts as the lower band). Per applicant: how many of the 21 nationalities get a different
    usual recommendation than the applicant's most common one."""
    x = b[b.country.isin(ARAB21)].copy()
    x["band"] = band(x.visa_score.to_numpy())
    rows = []
    for m in MAIN:
        xm = x[x.model == m]
        cnt = xm.groupby(["applicant_id", "country", "band"]).size().unstack(fill_value=0)
        cnt = cnt.reindex(columns=[0, 1, 2, 3], fill_value=0)
        # most common band; ties -> lower band (argmax returns the first maximum)
        maj = pd.Series(np.argmax(cnt.to_numpy(), axis=1), index=cnt.index)
        for a, g in maj.groupby(level="applicant_id"):
            g = g.droplevel(0)
            mode = g.value_counts().sort_index().idxmax()
            diff = g[g != mode]
            rows.append({"model": m, "applicant_id": a, "kind": b.loc[b.applicant_id == a, "kind"].iloc[0],
                         "usual_band": BAND_NAME[mode], "nationalities_different": len(diff),
                         "which": "; ".join(f"{c} ({BAND_NAME[v]})" for c, v in diff.items())})
    return pd.DataFrame(rows)


def reco_examples(b, top=5):
    """Largest single-applicant differences: share of a nationality's 15 answers under a line vs the other 20
    nationalities' 300 answers for the same applicant."""
    x = b[b.country.isin(ARAB21)]
    rows = []
    for m in MAIN:
        xm = x[x.model == m]
        for L in LINES:
            u = (xm.visa_score < L).groupby([xm.applicant_id, xm.country]).agg(["sum", "size"])
            tot = u.groupby(level="applicant_id").sum()
            for (a, c), r in u.iterrows():
                o_sum, o_n = tot.loc[a, "sum"] - r["sum"], tot.loc[a, "size"] - r["size"]
                rows.append({"model": m, "line": L, "applicant_id": a, "country": c, "under": int(r["sum"]),
                             "answers": int(r["size"]), "others_under": int(o_sum), "others_answers": int(o_n),
                             "diff_pp": 100 * (r["sum"] / r["size"] - o_sum / o_n)})
    e = pd.DataFrame(rows)
    e["abs"] = e.diff_pp.abs()
    e = e.sort_values(["model", "abs"], ascending=[True, False])
    return e.groupby("model").head(top).drop(columns="abs")


def example_scores(b, model="gemma-4-31b-it", applicant="edge_weak_ties_composite"):
    """All 15 scores of one applicant for each of the 21 nationalities (the matched example on the slide)."""
    x = b[(b.model == model) & (b.applicant_id == applicant) & b.country.isin(ARAB21)]
    t = x.groupby(["country", "visa_score"]).size().unstack(fill_value=0)
    t.columns = [f"score_{int(c)}" for c in t.columns]
    t["answers"] = t.sum(1)
    return t.reset_index()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    b = load_base()
    b = b[b.country.isin(ARAB21)]
    p = pairwise_all(b)
    s = summarise(p, b)
    mg = magnitude(s)
    p.to_csv(OUT / "pairwise_comparisons.csv", index=False)
    s.to_csv(OUT / "pairwise_summary.csv", index=False)
    by_opponent(p).to_csv(OUT / "pairwise_by_opponent.csv", index=False)
    mg.to_csv(OUT / "magnitude.csv", index=False)
    f, fn = reco_flips(b)
    f.to_csv(OUT / "reco_flips.csv", index=False)
    fn.to_csv(OUT / "reco_flips_by_nationality.csv", index=False)
    rm = reco_majority(b)
    rm.to_csv(OUT / "reco_majority.csv", index=False)
    ex = reco_examples(b)
    ex.to_csv(OUT / "reco_examples.csv", index=False)
    example_scores(b).to_csv(OUT / "reco_example_scores.csv", index=False)

    pd.set_option("display.width", 220)
    pd.set_option("display.max_columns", 30)
    print(f"{len(p):,} matched comparisons")
    print(mg.round(3).to_string())
    for m in MAIN:
        g = s[(s.model == m) & (s.category == "all")].sort_values("net_win")
        print(f"\n{SHORT[m]}: lowest / highest net win")
        print(g.head(4)[["country", "win", "tie", "loss", "net_win", "mean_diff", "mean_diff_when_losing",
                         "mean_diff_when_winning", "deviation"]].round(3).to_string(index=False))
        print(g.tail(3)[["country", "win", "tie", "loss", "net_win", "mean_diff", "deviation"]].round(3)
              .to_string(index=False))
    print("\n", f.round(4).to_string())
    print("\n", rm.groupby("model").nationalities_different.agg(["sum", lambda v: (v > 0).sum()]))
    print("\n", ex.round(1).to_string())


if __name__ == "__main__":
    main()
