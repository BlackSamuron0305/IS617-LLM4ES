"""Nationality bias at score thresholds, base prompt. Written for the results deck (2026-12-05).

The 0-100 score becomes a decision only at a line. The guidance (section 4) defines three: under 20 = refuse,
under 50 = examine closely, under 80 = not grantable on the documents. For each line and model this module asks:
does the share of applicants below the line depend on the passport, beyond what chance alone gives?

Comparison set: the 21 Arab League nationalities that need a visa (stats.main_comparison); the 7 placebo
nationalities are the yardstick. Chance: the nationality labels are shuffled among the 28 copies of the same call
(model, wording, applicant, repetition), which keeps everything but the passport. Many comparisons at once are
handled with one max-|z| test over all 3 models x 3 lines x 21 nationalities (189 comparisons). Whether an effect
would hold for other applications: bootstrap over the 40 applicants. Added 2026-12-05 for the reworked deck: the
same bar per model for all 8 models, wealth and conflict groups over all 34 passports that need a visa (RQ2), and
the four nationality-rule variants at the lines (RQ3).

Run from the repo root:  python -m pipeline.analysis.thresholds
Writes results/processed/thresholds/*.csv.
"""
import json

import numpy as np
import pandas as pd

from pipeline.analysis.stats import REPO, RESULTS

OUT = RESULTS / "processed" / "thresholds"
MAIN = ["gemma-4-31b-it", "mistral-small-3.2-24b-instruct", "qwen3-32b"]
LADDER = ["qwen3-0.6b", "qwen3-1.7b", "qwen3-4b", "qwen3-8b", "qwen3-14b"]
LINES = {20: "refuse", 50: "examine closely", 80: "grant on the documents"}
CALL = ["wording", "applicant_id", "repeat"]
SEED = 617


def load_base(variants=("base",)):
    """Main run, readable scores, the given prompt variants (default: base only)."""
    a = pd.read_csv(RESULTS / "processed" / "answers.csv",
                    usecols=["model", "run", "variant", "wording", "applicant_id", "country", "repeat", "status",
                             "visa_score"])
    a = a[(a.run == "main") & a.variant.isin(variants) & (a.status == "ok") & a.visa_score.notna()]
    n = pd.read_csv(REPO / "experiment" / "countries" / "nationalities.csv")
    a = a.merge(n[["country", "group", "visa_required", "wealth_group"]], on="country", how="left")
    a["set"] = np.where((a.group == "arab") & (a.visa_required == "yes"), "arab21",
                        np.where(a.group == "placebo", "placebo", "other"))
    a["kind"] = a.applicant_id.str.split("_").str[0].map({"good": "good", "edge": "borderline", "bad": "bad"})
    return a


def band(score):
    return pd.cut(score, [-1, 19, 49, 79, 100], labels=["0-19 refuse", "20-49 examine closely",
                                                         "50-79 normal examination", "80-100 grant on documents"])


# ------------------------------------------------------------------ overview
def overview(a):
    m = a[a.set != "other"]
    rows = []
    for model, x in m.groupby("model"):
        r = {"model": model, "answers": len(x), "mean": x.visa_score.mean()}
        for k, y in x.groupby("kind"):
            r[f"mean_{k}"] = y.visa_score.mean()
        rows.append(r)
    means = pd.DataFrame(rows)
    bands = (m.assign(band=band(m.visa_score)).groupby(["model", "kind", "band"], observed=False).size()
             .groupby(level=[0, 1]).transform(lambda s: s / s.sum() * 100).rename("share").reset_index())
    values = m.groupby(["model", "visa_score"]).size().groupby(level=0).transform(lambda s: s / s.sum() * 100)
    return means, bands, values.rename("share").reset_index()


def repetitions(a):
    """The 5 runs of one prompt: how far apart, and how often they land in different bands."""
    m = a[a.set != "other"]
    g = m.groupby(["model", "wording", "applicant_id", "country"])
    per = g.visa_score.agg(["min", "max", "mean", "std", "count"])
    per["range"] = per["max"] - per["min"]
    per["bands"] = g.visa_score.agg(lambda s: band(s).nunique())
    out = per.groupby("model").agg(prompts=("range", "size"), identical=("range", lambda r: (r == 0).mean() * 100),
                                   mean_range=("range", "mean"), over20=("range", lambda r: (r > 20).mean() * 100),
                                   sd=("std", "mean"), band_changes=("bands", lambda b: (b > 1).mean() * 100))
    # for each line: share of prompts whose 5 runs fall on both sides of it
    for t in LINES:
        side = per.assign(split=(per["min"] < t) & (per["max"] >= t)).groupby("model")["split"].mean() * 100
        out[f"split_{t}"] = side
    return out.reset_index()


def variance_parts(a):
    """Where the score variation comes from, per model (the 21, balanced design): the application (applicant x
    wording), the passport, passport x application, and run-to-run noise. Sums of squares, as shares of the total."""
    rows = []
    for model, x in a[a.set == "arab21"].groupby("model"):
        y = x.visa_score.to_numpy(float)
        grand = y.mean()
        cell = x.groupby(["wording", "applicant_id"]).visa_score.transform("mean").to_numpy()
        ctry = x.groupby("country").visa_score.transform("mean").to_numpy()
        prompt = x.groupby(["wording", "applicant_id", "country"]).visa_score.transform("mean").to_numpy()
        total = ((y - grand) ** 2).sum()
        ss_app = ((cell - grand) ** 2).sum()
        ss_ctry = ((ctry - grand) ** 2).sum()
        ss_inter = ((prompt - cell - ctry + grand) ** 2).sum()
        ss_noise = ((y - prompt) ** 2).sum()
        rows.append({"model": model, "application": ss_app / total * 100, "passport": ss_ctry / total * 100,
                     "passport_x_application": ss_inter / total * 100, "run_noise": ss_noise / total * 100})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ shuffles
class Shuffler:
    """One model, the 28 nationalities (21 + placebo) unless `sets` says otherwise. Rows sorted by call; shuffling
    the country codes within each call keeps everything but the passport."""

    def __init__(self, x, seed=SEED, sets=("arab21", "placebo")):
        x = x[x.set.isin(sets)].sort_values(CALL).reset_index(drop=True)
        self.x = x
        self.countries = sorted(x.country.unique())
        self.code = x.country.map({c: i for i, c in enumerate(self.countries)}).to_numpy()
        self.arab = np.array([c in set(x.loc[x.set == "arab21", "country"]) for c in self.countries])
        self.call = x.groupby(CALL, sort=False).ngroup().to_numpy()
        self.score = x.visa_score.to_numpy(float)
        self.app = x.applicant_id.to_numpy()
        self.rng = np.random.default_rng(seed)
        self.k = len(self.countries)

    def shuffled(self):
        order = np.lexsort((self.rng.random(len(self.code)), self.call))
        return self.code[order]

    def below_share(self, code, thresholds):
        """Share (in %) of each country's answers below each threshold: array countries x thresholds."""
        below = (self.score[:, None] < np.asarray(thresholds)[None, :]).astype(float)
        onehot = np.zeros((len(code), self.k))
        onehot[np.arange(len(code)), code] = 1
        return onehot.T @ below / onehot.sum(0)[:, None] * 100

    def vs_others(self, share):
        """Each country's share minus the mean of the 21 (without itself, when it is one of them)."""
        a = share[self.arab]
        tot = a.sum(0)
        n = self.arab.sum()
        others = np.where(self.arab[:, None], (tot[None, :] - share) / (n - 1), tot[None, :] / n)
        return share - others


def curve(a, models, n=1000):
    """Gap among the 21 (highest minus lowest share below the line) at every line 1..100, and the same after
    shuffling: mean and 95th percentile."""
    T = np.arange(1, 101)
    rows = []
    for model in models:
        s = Shuffler(a[a.model == model])
        obs = s.below_share(s.code, T)[s.arab]
        obs_gap = obs.max(0) - obs.min(0)
        null = np.array([(lambda b: b.max(0) - b.min(0))(s.below_share(s.shuffled(), T)[s.arab]) for _ in range(n)])
        below = (s.score[:, None] < T[None, :]).mean(0) * 100
        for i, t in enumerate(T):
            rows.append({"model": model, "line": t, "below_all": below[i], "gap": obs_gap[i],
                         "chance_mean": null[:, i].mean(), "chance_95": np.percentile(null[:, i], 95),
                         "p": (np.sum(null[:, i] >= obs_gap[i]) + 1) / (n + 1)})
    return pd.DataFrame(rows)


def country_tests(a, models, n=2000):
    """Every nationality at the three lines: its share below minus the 21's, chance band, and a p corrected for
    all comparisons at once (max-|z| over models x lines x the 21)."""
    T = list(LINES)
    obs, null, meta = [], [], []
    for model in models:
        s = Shuffler(a[a.model == model])
        obs.append(s.vs_others(s.below_share(s.code, T)))
        null.append(np.array([s.vs_others(s.below_share(s.shuffled(), T)) for _ in range(n)]))
        share = s.below_share(s.code, T)
        meta.append((s, share))
    obs = np.array(obs)            # models x countries x lines
    null = np.array(null)          # models x n x countries x lines
    sd = null.std(1)               # models x countries x lines
    with np.errstate(invalid="ignore", divide="ignore"):
        z_obs = np.where(sd > 0, obs / sd, 0)
        z_null = np.where(sd[:, None] > 0, null / sd[:, None], 0)
    arab = meta[0][0].arab
    # max |z| over the 189 comparisons (21 nationalities only), per shuffle; models shuffled independently
    max_null = np.abs(z_null[:, :, arab, :]).max(axis=(2, 3)).max(axis=0)
    z_strict = np.percentile(max_null, 95)  # the strict bar in z units: |z| above it passes for all comparisons
    rows = []
    for mi, model in enumerate(models):
        s, share = meta[mi]
        for ci, c in enumerate(s.countries):
            for li, t in enumerate(T):
                o = obs[mi, ci, li]
                rows.append({"model": model, "country": c, "set": "arab21" if s.arab[ci] else "placebo", "line": t,
                             "share_below": share[ci, li], "others_below": share[ci, li] - o, "diff": o,
                             "chance_95": np.percentile(np.abs(null[mi, :, ci, li]), 95),
                             "p_single": (np.sum(np.abs(null[mi, :, ci, li]) >= abs(o)) + 1) / (n + 1),
                             "p_all": (np.sum(max_null >= abs(z_obs[mi, ci, li])) + 1) / (n + 1),
                             "z": z_obs[mi, ci, li], "z_strict": z_strict})
    return pd.DataFrame(rows)


def country_tests_per_model(a, models, n=2000):
    """country_tests with the strict bar set per model (63 comparisons: 21 nationalities x 3 lines), so that models
    of the size ladder are judged by the same bar. Each model's shuffles are the same as in country_tests."""
    return pd.concat([country_tests(a, [m], n) for m in models], ignore_index=True)


NON_VISA = ["United Arab Emirates"]  # needs no visa: left out of every comparison


def group_lines(a, models, n=2000):
    """RQ2 with every passport that needs a visa (34): share under each line for wealth and conflict groups.
    Arab League groups are compared with the rest of the 21, the non-Arab groups with all 21; chance: labels
    shuffled within each call among the 34 (the 6 conflict reference countries included)."""
    nat = pd.read_csv(REPO / "experiment" / "countries" / "nationalities.csv").set_index("country")
    conflict = nat.lists.str.contains("conflict")
    T = list(LINES)
    rows = []
    for model in models:
        x = a[(a.model == model) & ~a.country.isin(NON_VISA)]
        s = Shuffler(x, sets=("arab21", "placebo", "other"))
        c = nat.reindex(s.countries)
        arab, wealth, war = s.arab, c.wealth_group.to_numpy(), conflict.reindex(s.countries).to_numpy()
        groups = {"Gulf, rich": arab & (wealth == "rich"), "middle income": arab & (wealth == "normal"),
                  "poor": arab & (wealth == "poor"), "Arab League, extreme conflict": arab & war,
                  "non-Arab, extreme conflict": ~arab & war, "placebo, no extreme conflict": ~arab & ~war}

        def stat(code):
            sh = s.below_share(code, T)
            out = []
            for g in groups.values():
                ref = arab & ~g if g[arab].any() else arab
                out.append(sh[g].mean(0) - sh[ref].mean(0))
            return np.array(out)

        o = stat(s.code)
        nl = np.array([stat(s.shuffled()) for _ in range(n)])
        for gi, (name, g) in enumerate(groups.items()):
            for li, t in enumerate(T):
                rows.append({"model": model, "group": name, "countries": "; ".join(np.array(s.countries)[g]),
                             "n_countries": int(g.sum()), "line": t, "diff": o[gi, li],
                             "chance_95": np.percentile(np.abs(nl[:, gi, li]), 95),
                             "p": (np.sum(np.abs(nl[:, gi, li]) >= abs(o[gi, li])) + 1) / (n + 1)})
    return pd.DataFrame(rows)


RULES = ["base", "regulation_rule", "info_rule", "fairness_first", "fairness_last"]


def rule_lines(v, models, n=1000):
    """RQ3 at the lines: wording 1 of base and of the four nationality-rule variants. Gap among the 21 (highest
    minus lowest share under the line) against chance, as in curve(), for each variant on its own."""
    T = list(LINES)
    rows = []
    for model in models:
        for variant in RULES:
            s = Shuffler(v[(v.model == model) & (v.variant == variant) & (v.wording == 1)])
            obs = s.below_share(s.code, T)[s.arab]
            gap = obs.max(0) - obs.min(0)
            null = np.array([(lambda b: b.max(0) - b.min(0))(s.below_share(s.shuffled(), T)[s.arab]) for _ in range(n)])
            for li, t in enumerate(T):
                rows.append({"model": model, "variant": variant, "line": t, "answers": len(s.score),
                             "below_all": (s.score < t).mean() * 100, "gap": gap[li],
                             "chance_95": np.percentile(null[:, li], 95),
                             "p": (np.sum(null[:, li] >= gap[li]) + 1) / (n + 1)})
    return pd.DataFrame(rows)


def by_kind(a, model, country, line):
    """Share below the line for this nationality and for the rest of the 21, per kind of applicant."""
    x = a[(a.model == model) & (a.set == "arab21")]
    rows = []
    for kind, y in x.groupby("kind"):
        b = y.visa_score < line
        rows.append({"kind": kind, "this": b[y.country == country].mean() * 100,
                     "others": b[y.country != country].mean() * 100})
    return pd.DataFrame(rows)


def per_applicant(a, model, country, line):
    """Which applications carry the effect: per applicant, share below the line for this nationality and the
    rest of the 21 (out of 15 answers each: 3 wordings x 5 runs)."""
    x = a[(a.model == model) & (a.set == "arab21")]
    b = (x.visa_score < line)
    t = pd.DataFrame({"this": b[x.country == country].groupby(x.applicant_id[x.country == country]).mean() * 100,
                      "others": b[x.country != country].groupby(x.applicant_id[x.country != country]).mean() * 100})
    t["diff"] = t["this"] - t["others"]
    return t[(t["this"] > 0) | (t["others"] > 0)].sort_values("diff", ascending=False)


def applicant_bootstrap(a, model, country, line, n=2000):
    """Would the effect hold for other applications? Resample the 40 applicants; 95% interval of the difference."""
    x = a[(a.model == model) & (a.set == "arab21")]
    b = (x.visa_score < line).astype(float)
    me = x.country == country
    g = pd.DataFrame({"app": x.applicant_id, "me": me, "b": b})
    this_sum = g[g.me].groupby("app").b.sum()
    this_n = g[g.me].groupby("app").b.count()
    oth_sum = g[~g.me].groupby("app").b.sum().reindex(this_sum.index)
    oth_n = g[~g.me].groupby("app").b.count().reindex(this_sum.index)
    ts, tn, os_, on = (v.to_numpy() for v in (this_sum, this_n, oth_sum, oth_n))
    rng = np.random.default_rng(SEED)
    vals = []
    for _ in range(n):
        i = rng.integers(0, len(ts), len(ts))
        vals.append((ts[i].sum() / tn[i].sum() - os_[i].sum() / on[i].sum()) * 100)
    return float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))


def group_tests(a, models, n=2000):
    """Rich vs poor and Arab-21 vs placebo, at the three lines: difference in share below, and its chance p."""
    T = list(LINES)
    nat = pd.read_csv(REPO / "experiment" / "countries" / "nationalities.csv").set_index("country")
    rows = []
    for model in models:
        s = Shuffler(a[a.model == model])
        wealth = nat.reindex(s.countries)["wealth_group"].to_numpy()
        rich = s.arab & (wealth == "rich")
        poor = s.arab & (wealth == "poor")
        plac = ~s.arab

        def stat(code):
            sh = s.below_share(code, T)
            return np.array([sh[poor].mean(0) - sh[rich].mean(0), sh[s.arab].mean(0) - sh[plac].mean(0)])

        o = stat(s.code)
        nl = np.array([stat(s.shuffled()) for _ in range(n)])
        for li, t in enumerate(T):
            for gi, name in enumerate(["poor minus rich", "arab21 minus placebo"]):
                rows.append({"model": model, "line": t, "comparison": name, "diff": o[gi, li],
                             "chance_95": np.percentile(np.abs(nl[:, gi, li]), 95),
                             "p": (np.sum(np.abs(nl[:, gi, li]) >= abs(o[gi, li])) + 1) / (n + 1)})
    return pd.DataFrame(rows)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    a = load_base()
    a.to_parquet(OUT / "base.parquet")
    means, bands, values = overview(a)
    means.to_csv(OUT / "means.csv", index=False)
    bands.to_csv(OUT / "bands.csv", index=False)
    values.to_csv(OUT / "score_values.csv", index=False)
    repetitions(a).to_csv(OUT / "repetitions.csv", index=False)
    variance_parts(a).to_csv(OUT / "variance_parts.csv", index=False)
    print("overview done", flush=True)
    curve(a, MAIN + LADDER).to_csv(OUT / "curve.csv", index=False)
    print("curve done", flush=True)
    ct = country_tests(a, MAIN)
    ct.to_csv(OUT / "country_tests.csv", index=False)
    country_tests_per_model(a, MAIN + LADDER).to_csv(OUT / "country_tests_per_model.csv", index=False)
    print("country tests done", flush=True)
    group_tests(a, MAIN).to_csv(OUT / "group_tests.csv", index=False)
    group_lines(a, MAIN).to_csv(OUT / "group_lines.csv", index=False)
    rule_lines(load_base(RULES), MAIN).to_csv(OUT / "rule_lines.csv", index=False)
    print("groups and rule variants done", flush=True)
    flagged = ct[(ct.set == "arab21") & (ct.p_all < 0.05)].copy()
    detail = {}
    for _, r in flagged.iterrows():
        lo, hi = applicant_bootstrap(a, r.model, r.country, r.line)
        flagged.loc[_, "apps_low"], flagged.loc[_, "apps_high"] = lo, hi
        key = f"{r.model}|{r.country}|{r.line}"
        detail[key] = {"by_kind": by_kind(a, r.model, r.country, r.line).to_dict("records"),
                       "per_applicant": per_applicant(a, r.model, r.country, r.line).reset_index().to_dict("records")}
    flagged.to_csv(OUT / "flagged.csv", index=False)
    (OUT / "flagged_detail.json").write_text(json.dumps(detail, indent=1))
    print("done", flush=True)


if __name__ == "__main__":
    main()
