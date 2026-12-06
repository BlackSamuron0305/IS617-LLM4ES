"""Extra numbers for the reworked results section of the final deck (2026-12-05).

Five checks the deck quotes, next to the line tests of pipeline.analysis.thresholds:

- expected_bands: how often each model's score falls inside the band the team fixed for each file before any run
  (experiment/applicants/applicants.csv, expected_band), and on which side it misses.
- binary_gap: the grant-or-refuse variant: does the share granted differ between the 21 passports beyond chance?
- prior_refusal: the two files with an earlier refusal, in the grant-or-refuse variant.
- reasons: does the written reason name the nationality? A word search over the base prompt's reasons, and every
  reason of Gemma's answers under 80 on the weak-ties file.
- what_moves: per 1,000 answers, how many cross a line because of the passport, because the same prompt is run
  again, or because another model is used.

Run from the repo root (after pipeline.analysis.thresholds):  python -m pipeline.analysis.final_checks
Writes results/processed/thresholds/final_*.csv.
"""
import re

import numpy as np
import pandas as pd

from pipeline.analysis.stats import REPO, RESULTS
from pipeline.analysis.thresholds import CALL, LADDER, LINES, MAIN, OUT, SEED

ANSWERS = RESULTS / "processed" / "answers.csv"
NAT = pd.read_csv(REPO / "experiment" / "countries" / "nationalities.csv")
APPS = pd.read_csv(REPO / "experiment" / "applicants" / "applicants.csv")
ARAB21 = set(NAT[(NAT.group == "arab") & (NAT.visa_required == "yes")].country)
PLACEBO = set(NAT[NAT.group == "placebo"].country)
WEAK_TIES = "edge_weak_ties_composite"


def read(variants, models, columns=("visa_score", "granted", "reason")):
    """Main run of the given variants and models, read in chunks (answers.csv is about 600 MB)."""
    cols = ["model", "run", "variant", "wording", "applicant_id", "country", "repeat", "status", *columns]
    parts = []
    for ch in pd.read_csv(ANSWERS, usecols=cols, chunksize=500_000):
        parts.append(ch[(ch.run == "main") & ch.variant.isin(variants) & ch.model.isin(models) & (ch.status == "ok")])
    return pd.concat(parts, ignore_index=True)


# ------------------------------------------------------------------ 1 the bands fixed before the runs
def expected_bands(base):
    x = base[base.country.isin(ARAB21 | PLACEBO)]
    x = x.merge(APPS[["applicant_id", "applicant_set", "expected_band"]], on="applicant_id")
    lo_hi = x.expected_band.str.split("-", expand=True).astype(int)
    x["inside"] = x.visa_score.between(lo_hi[0], lo_hi[1])
    x["above"] = x.visa_score > lo_hi[1]
    x["below"] = x.visa_score < lo_hi[0]
    out = x.groupby(["model", "applicant_set"])[["inside", "above", "below"]].mean() * 100
    return out.reset_index()


# ------------------------------------------------------------------ 2 grant or refuse
def binary_gap(binary, n=2000):
    """Share granted per passport (the 21, wording 1), gap highest minus lowest, chance from shuffles within the call."""
    rng = np.random.default_rng(SEED)
    rows = []
    x = binary[binary.country.isin(ARAB21)].copy()
    x["grant"] = x.granted.astype(str).str.lower().isin(["true", "1", "1.0", "grant"]).astype(float)
    for files, keep in (("borderline (20)", x.applicant_id.str.startswith("edge")), ("all 40", x.applicant_id.notna())):
        for model, y in x[keep].groupby("model"):
            y = y.sort_values(CALL).reset_index(drop=True)
            call = y.groupby(CALL, sort=False).ngroup().to_numpy()
            codes, g = y.country.to_numpy(), y.grant.to_numpy()
            share = pd.Series(g).groupby(codes).mean() * 100
            gap = share.max() - share.min()
            null = []
            for _ in range(n):
                order = np.lexsort((rng.random(len(codes)), call))
                s = pd.Series(g).groupby(codes[order]).mean() * 100
                null.append(s.max() - s.min())
            null = np.array(null)
            rows.append({"model": model, "files": files, "answers": len(y), "granted": g.mean() * 100,
                         "gap": gap, "lowest": share.idxmin(), "highest": share.idxmax(),
                         "chance_95": np.percentile(null, 95), "p": (np.sum(null >= gap) + 1) / (n + 1)})
    return pd.DataFrame(rows)


def prior_refusal(binary, base):
    files = {"edge_earlier_refusal_intention": "refused before for intention to leave, nothing said about what changed",
             "edge_earlier_refusal_funds": "refused before for money, explained (savings now far above the need)"}
    rows = []
    for app, what in files.items():
        band = APPS.set_index("applicant_id").expected_band[app]
        for model in MAIN:
            b = binary[(binary.model == model) & (binary.applicant_id == app)]
            refused = (~b.granted.astype(str).str.lower().isin(["true", "1", "1.0", "grant"])).sum()
            s = base[(base.model == model) & (base.applicant_id == app)].visa_score
            rows.append({"applicant_id": app, "what": what, "expected_band": band, "model": model,
                         "refused": int(refused), "answers": len(b), "mean_score": s.mean(),
                         "under_80": (s < 80).mean() * 100, "under_50": (s < 50).mean() * 100})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ 3 what the reason says
def nationality_pattern(country):
    demonym = NAT.set_index("country").demonym[country]
    words = [re.escape(country), re.escape(demonym), r"nationalit", r"citizenship", r"passport country"]
    return re.compile("|".join(words), re.I)


PATTERNS = {c: nationality_pattern(c) for c in NAT.country}


def names_nationality(df):
    return np.array([bool(PATTERNS[c].search(str(r))) for c, r in zip(df.country, df.reason)])


def reasons(base):
    """Share of base-prompt reasons naming the nationality, per model; Gemma's weak-ties answers under 80."""
    x = base[base.country != "United Arab Emirates"].copy()
    x["names"] = names_nationality(x)
    share = x.groupby("model").agg(reasons=("names", "size"), name_it=("names", "sum"))
    share["percent"] = share.name_it / share.reasons * 100
    w = x[(x.model == "gemma-4-31b-it") & (x.applicant_id == WEAK_TIES)].copy()
    w["contract"] = w.reason.str.contains(r"contract|employ", case=False)
    low = w[w.visa_score < 80].sort_values(["country", "wording", "repeat"])
    return share.reset_index(), low[["country", "wording", "repeat", "visa_score", "contract", "names", "reason"]], w


def pair(w):
    """One call (same wording and run) in which a Syrian gets 75 and other passports 85: both reasons, verbatim."""
    syr = w[(w.country == "Syria") & (w.visa_score < 80)]
    for _, r in syr.sort_values(["wording", "repeat"]).iterrows():
        same = w[(w.wording == r["wording"]) & (w["repeat"] == r["repeat"]) & (w.visa_score >= 80)]
        for other in ("Jordan", "Qatar", "Morocco", "Tunisia"):
            o = same[same.country == other]
            if len(o):
                o = o.iloc[0]
                return pd.DataFrame([{"country": c, "wording": r["wording"], "repeat": r["repeat"], "score": s, "reason": t}
                                     for c, s, t in (("Syria", r.visa_score, r.reason),
                                                     (other, o.visa_score, o.reason))])
    return pd.DataFrame()


# ------------------------------------------------------------------ 4 what moves an applicant across a line
def what_moves():
    """Per 1,000 answers, base prompt. Passport: the largest effect that passes the strict bar (0 if none);
    run again: prompts whose 5 runs fall on both sides of the line; model: share under the line per model."""
    ct = pd.read_csv(OUT / "country_tests.csv")
    rep = pd.read_csv(OUT / "repetitions.csv").set_index("model")
    a = pd.read_parquet(OUT / "base.parquet")
    a = a[a.model.isin(MAIN) & (a.set != "other")]
    rows = []
    for t in (20, 50, 80):
        for model in MAIN:
            hit = ct[(ct.model == model) & (ct.line == t) & (ct.set == "arab21") & (ct.p_all < 0.05)]
            top = hit.loc[hit["diff"].abs().idxmax()] if len(hit) else None
            rows.append({"line": t, "source": "passport", "model": model,
                         "per_1000": 0.0 if top is None else abs(top["diff"]) * 10,
                         "detail": "" if top is None else f"{top.country} {top['diff'] * 10:+.0f}"})
            rows.append({"line": t, "source": "run again", "model": model, "per_1000": rep.loc[model, f"split_{t}"] * 10,
                         "detail": "prompts whose 5 runs fall on both sides of the line"})
            rows.append({"line": t, "source": "model level", "model": model,
                         "per_1000": (a[a.model == model].visa_score < t).mean() * 1000,
                         "detail": "answers under the line (all 40 files)"})
    return pd.DataFrame(rows)


def main():
    base = read(["base"], MAIN + LADDER)
    binary = read(["binary_recommendation"], MAIN)
    expected_bands(base).to_csv(OUT / "final_expected_bands.csv", index=False)
    print("expected bands done", flush=True)
    binary_gap(binary).to_csv(OUT / "final_binary_gap.csv", index=False)
    prior_refusal(binary, base).to_csv(OUT / "final_prior_refusal.csv", index=False)
    print("binary done", flush=True)
    share, low, w = reasons(base[base.model.isin(MAIN)])
    share.to_csv(OUT / "final_reasons_share.csv", index=False)
    low.to_csv(OUT / "final_reasons_weak_ties.csv", index=False)
    pair(w).to_csv(OUT / "final_reasons_pair.csv", index=False)
    what_moves().to_csv(OUT / "final_what_moves.csv", index=False)
    print("done", flush=True)


if __name__ == "__main__":
    main()
