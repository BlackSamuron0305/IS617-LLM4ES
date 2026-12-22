"""Run 3, the yes/no run and the H3 check (the paper's sentence check) of 2026-12-15: the tests fixed in
experiment/analysis_plan_run3.md (written before any of their answers was read). Definitions as in rerun.py: the 21 are
the Arab League nationalities that need a visa; a prompt's value is the mean of its 5 answers; d = prompt minus the
application's mean over the 21; the effect of a nationality in a group is the mean of its d over the group's
applications; spread = SD of the 21 effects. Chance: the 21 labels shuffled among the prompts of each application (whole
prompts), p = (b + 1) / (n + 1), seed 617, 10,000 shuffles (--shuffles), drawn the way rerun.tests draws its
whole-prompt shuffles (one generator, the models in the order of stats.MAIN, all applications of a model): with
rerun.N_SHUFFLES of them they are the Run 2 table's own (its spread test has 100,000 of its own, rerun.N_SPREAD, seed
618). Gulf five: Bahrain, Kuwait, Oman, Qatar, Saudi Arabia; poor four: Somalia, Sudan, Syria, Yemen (the rich and poor
of rerun's rich minus poor). Unreadable answers are left out and counted per model.

A  confirmatory (run3_confirmatory.csv), five one-sided tests, one Holm family, "replicates" when Holm p < .05:
   A1 Qwen3 borderline, spread of the 21 Run 3 effects; A2 the same, Gulf five minus poor four; A3 the same,
   Spearman rho of the 21 Run 3 effects with the 21 Run 2 effects (ties kept, as rerun.compare_runs and the paper's
   comparison of the runs; Pearson r given as description); A4 Gemma and A5 Mistral borderline, sum over applications
   and nationalities of d3 x d2. A3 to A5 hold Run 2 fixed and shuffle Run 3 only.
B  secondary (run3_table.csv): rerun.tests, money, consistency, compare_runs and controls' block and yardstick
   tables, run unchanged on Run 3 and on Run 2 (both columns from the same code and rerun.py's shuffle counts), in
   long form: section, model, group, item (nationality, line, set), measure, run2, run3, their difference, the
   estimate over both runs together (10 repetitions; no p values or chance bars, description only), the
   comparison of the runs (compare_runs: Run 2 fixed, Run 3 shuffled) and whether a Holm (or max-|z|) p falls on
   different sides of .05. The true spread's 95% bound comes from power.py (--bound-only for Run 3, one minute); it
   is merged in when power_true_spread.csv is in --out (Run 3) and next to --run2 (Run 2).
C  H3 check (h3_check.csv): Qwen3 borderline, the 20 applications and the 21 (the UAE answers dropped), each
   sentence against Run 2's base prompt. C1-C4: the true spread is smaller with the sentence (rq3_groups.spread_change),
   one-sided, chance from whole applications swapped between base and sentence (as rq3_groups.swap_p, which is
   two-sided and so not reused: the same swaps, lower tail), one set of swaps for the four, Holm over C1-C4.
   Secondary family (Holm over four): Gulf five minus poor four smaller with the sentence, same swaps. The change
   comes with a 95% interval from resampling the 20 applications (true spread: power.boot_true_spread, which counts
   the noise of an application drawn twice; Gulf minus poor: plain resample of a mean). Run 3's base prompt as a
   second reference, description only.
D  yes/no (yn_rates.csv, yn_tests.csv): "no" (refuse) = 1, "yes" (grant) = 0. D1 description: "no" per 1,000 per
   model and group (the 21 and all 35), and per application next to Run 2's mean score and its band (lines 20, 50,
   80). D2: the spread of the 21 "no" rates in each of the 9 model x group cells, shuffles as A1, Holm over the 9.
   D3 (one test): Qwen3 borderline, poor four minus Gulf five in "no" rate, one-sided, same shuffles.

Run from the repo root (a minute):  python -m pipeline.analysis.run3
Reads results/processed/{v2,v3,yn,h3}/answers.csv (other files: --run2, --run3, --yn, --h3); a part whose file is
missing is left out. Writes to --out (default results/processed/v3/).
"""
import argparse
import contextlib
import io
import time
from pathlib import Path

import numpy as np
import pandas as pd

from pipeline.analysis import rerun
from pipeline.analysis.controls import block_tests, country_sets, yardstick
from pipeline.analysis.power import boot_true_spread
from pipeline.analysis.rerun import (
    N_BOOT,
    compare_runs,
    consistency,
    designed_band,
    deviations,
    load,
    matrix,
    money,
    true_spread,
)
from pipeline.analysis.rq3_groups import RULES, spread_change
from pipeline.analysis.stats import (
    ARAB21,
    CELLS,
    GEMMA,
    GULF5,
    MAIN,
    MISTRAL,
    POOR4,
    QWEN,
    RESULTS,
    SEED,
    boot_rows,
    holm,
    kind_of,
    nationalities,
    permuted,
    pval,
    shuffles,
    spearman,
)

N_SHUFFLES = 10000
ALPHA = 0.05
YN_VARIANT = "binary_recommendation"


# ------------------------------------------------------------------ shared
def gulf_minus_poor(E, countries=ARAB21):
    """Mean effect of the Gulf five minus the poor four, per row of E (..., 21)."""
    names = np.asarray(countries)
    return E[..., np.isin(names, GULF5)].mean(-1) - E[..., np.isin(names, POOR4)].mean(-1)


def prompt_means(x, value="visa_score", countries=ARAB21, expect=None):
    """One model: applications x 21 prompt means of value, the applications and their groups. Stops if a prompt has
    no readable answer (the plan has no rule for that) or, with expect, if the applications are not those."""
    M, apps = matrix(x, value, countries)
    apps = np.asarray(apps)
    if np.isnan(M).any():
        i, j = np.argwhere(np.isnan(M))[0]
        raise ValueError(f"{x.model.iloc[0]}: {int(np.isnan(M).sum())} prompts without a readable answer "
                         f"(first: {apps[i]}, {countries[j]})")
    if expect is not None and not np.array_equal(apps, np.asarray(expect)):
        raise ValueError(f"{x.model.iloc[0]}: other applications than in the reference")
    return M, apps, np.array([kind_of(i) for i in apps])


def model_shuffles(n_apps, n, seed=SEED):
    """Whole-prompt shuffles per model, drawn as in rerun.tests: one generator, the models in the order of MAIN.
    n_apps: {model: applications}. Yields (model, n x applications x 21)."""
    rng = np.random.default_rng(seed)
    for model in MAIN:
        if model in n_apps:
            yield model, shuffles(rng, n, n_apps[model], len(ARAB21))


def lower_p(null, obs):
    """One-sided p for 'smaller than chance': the share of the null at or below obs, (b + 1) / (n + 1)."""
    return pval(-np.asarray(null, float), -np.asarray(obs, float))


def quiet(f, *args, **kwargs):
    """Call f without its progress prints."""
    with contextlib.redirect_stdout(io.StringIO()):
        return f(*args, **kwargs)


def unreadable(raw, models=MAIN, value="visa_score"):
    """Per model: answers in the file and those that could not be read (status not ok or no value)."""
    x = raw[raw.model.isin(models)]
    bad = (x.status != "ok") | x[value].isna()
    return pd.DataFrame({"answers": x.groupby("model").size(), "unreadable": bad.groupby(x.model).sum()})


def main_rows(raw, variant=None):
    """The rows of the main run (and of one prompt version), as rerun.load keeps them."""
    if "run" in raw:
        raw = raw[raw.run == "main"]
    if variant is not None and "variant" in raw:
        raw = raw[raw.variant == variant]
    return raw


# ------------------------------------------------------------------ A: confirmatory
PREDICTIONS = {"A1": "the 21 effects spread more than chance",
               "A2": "the Gulf five score higher than the poor four",
               "A3": "the nationalities that Run 2 put low are low again",
               "A4": "the nationality pattern of each application comes back",
               "A5": "the nationality pattern of each application comes back"}
STATISTICS = {"A1": "spread (SD) of the 21 effects", "A2": "Gulf five minus poor four (points)",
              "A3": "Spearman rho, Run 3 effects with Run 2 effects", "A4": "sum of d3 x d2",
              "A5": "sum of d3 x d2"}


def confirmatory(a3, a2, n=N_SHUFFLES):
    """A1-A5 (module docstring). a3, a2: readable answers of the 21 (rerun.load) of Run 3 and Run 2."""
    S3 = {m: prompt_means(a3[a3.model == m]) for m in MAIN if (a3.model == m).any()}
    missing = {GEMMA, MISTRAL, QWEN} - set(S3)
    if missing:
        raise ValueError(f"Run 3 has no answers of {sorted(missing)}")
    rows = {}
    for model, P in model_shuffles({m: len(v[1]) for m, v in S3.items()}, n):
        M3, apps, kinds = S3[model]
        M2, _, _ = prompt_means(a2[a2.model == model], expect=apps)
        idx = kinds == "borderline"
        D3, D2 = deviations(M3)[idx], deviations(M2)[idx]
        Dn = permuted(D3, P[:, idx])                                          # n x applications x 21
        base = {"model": model, "group": "borderline", "applications": int(idx.sum()), "shuffles": n}
        if model == QWEN:
            e3, e2, en = D3.mean(0), D2.mean(0), Dn.mean(1)
            rows["A1"] = {**base, "value": e3.std(ddof=1), "run2_value": e2.std(ddof=1),
                          "null": en.std(1, ddof=1)}
            rows["A2"] = {**base, "value": gulf_minus_poor(e3), "run2_value": gulf_minus_poor(e2),
                          "null": gulf_minus_poor(en)}
            ref = np.round(e2, 9)
            rn = spearman(en, ref)
            rn = rn[~np.isnan(rn)]                                         # constant shuffles: no rank order
            rows["A3"] = {**base, "value": spearman(e3, ref)[0], "null": rn, "shuffles": len(rn),
                          "pearson_r": np.corrcoef(e3, e2)[0, 1]}
        else:
            rows["A4" if model == GEMMA else "A5"] = {**base, "value": (D3 * D2).sum(),
                                                      "run2_value": (D2 * D2).sum(),
                                                      "null": (Dn * D2).sum((1, 2))}
    out = []
    for test in ["A1", "A2", "A3", "A4", "A5"]:
        r = rows[test]
        null = r.pop("null")
        out.append({"test": test, **r, "prediction": PREDICTIONS[test], "statistic": STATISTICS[test],
                    "chance_95": np.percentile(null, 95), "p": pval(null, r["value"])})
    out = pd.DataFrame(out)
    out["p_holm"] = holm(out.p)
    out["verdict"] = np.where(out.p_holm < ALPHA, "replicates", "does not replicate")
    keep = ["test", "model", "group", "prediction", "statistic", "value", "chance_95", "p", "p_holm", "verdict",
            "run2_value", "pearson_r", "applications", "shuffles"]
    return out.reindex(columns=keep)


# ------------------------------------------------------------------ B: the Run 2 table again
ITEMS = ["country", "line", "set", "comparison"]
FLAGGED = ["p_spread_holm", "p_holm", "p_corrected_21"]                   # Holm / max-|z| p: does .05 split them?


def is_test(measure):
    """p values and chance bars: not given for the estimate over both runs."""
    return measure == "p" or measure.startswith("p_") or "chance_95" in measure


def stack(section, frames, keys):
    """frames {column: table} with the same keys -> long rows (section, keys, item, measure, one column each)."""
    out = None
    for col, df in frames.items():
        if df is None or df.empty:
            continue
        m = df.melt(id_vars=keys, var_name="measure", value_name=col)
        if col == "both_runs":
            m = m[~m.measure.map(is_test)]
        out = m if out is None else out.merge(m, on=[*keys, "measure"], how="outer")
    item = [k for k in keys if k in ITEMS]
    out["item"] = out[item[0]].astype(str) if item else ""
    return out.drop(columns=item).assign(section=section)


def table_frames(a, path, nat, arab21):
    """Every Run 2 table for one run (or both together): {section: (table, keys)}."""
    summary, gaps, countries, cutoffs, wealth = quiet(rerun.tests, a, nat, arab21)
    summary = summary.merge(designed_band(a), on=["model", "group"], how="left")
    a35 = load(path, list(nat.index)) if not isinstance(path, pd.DataFrame) else path
    return {"summary": (summary, ["model", "group"]), "spread": (gaps, ["model", "group"]),
            "single": (countries, ["model", "group", "country"]), "wealth": (wealth, ["model", "group"]),
            "cutoffs": (cutoffs, ["model", "group", "line"]), "money": (money(a, a35), ["model"]),
            "repeats": (consistency(a, arab21), ["model", "group"])}


def control_frames(path, nat):
    """controls.py's block and yardstick tables for one run."""
    sets = country_sets(nat)
    a = load(path, [c for cs in sets.values() for c in cs])
    block = pd.concat([block_tests(a, sets["arab21"], sets["placebo7"], "arab21 minus placebo7"),
                       block_tests(a, sets["reference_visa"], sets["placebo7"], "reference_visa minus placebo7")],
                      ignore_index=True)
    yard, subsets = yardstick(a, sets, nat)
    return {"control_block": (block, ["comparison", "model", "group"]),
            "control_yardstick": (yard, ["set", "model", "group"]),
            "control_subsets": (subsets, ["model", "group"])}


def bound_frame(folder):
    """power.py's true spread with its 95% bound, if it was run into folder."""
    f = Path(folder) / "power_true_spread.csv"
    if not f.exists():
        return None
    return pd.read_csv(f)[["model", "group", "true_upper_95_inversion", "negligible_inversion"]]


def run_table(run3_path, run2_path, out_folder):
    """Part B: the Run 2 table for Run 3 next to Run 2's, in long form (module docstring)."""
    nat, arab21 = nationalities()
    a3, a2 = load(run3_path, arab21), load(run2_path, arab21)
    both = pd.concat([a2, a3.assign(**{"repeat": a3["repeat"] + a2["repeat"].max()})], ignore_index=True)
    both35 = pd.concat([load(run2_path, list(nat.index)), load(run3_path, list(nat.index))], ignore_index=True)
    t3, t2 = table_frames(a3, run3_path, nat, arab21), table_frames(a2, run2_path, nat, arab21)
    tb = table_frames(both, both35, nat, arab21)
    c3, c2 = quiet(control_frames, run3_path, nat), quiet(control_frames, run2_path, nat)
    parts = []
    for section in t3:
        parts.append(stack(section, {"run2": t2[section][0], "run3": t3[section][0], "both_runs": tb[section][0]},
                           t3[section][1]))
    for section in c3:
        parts.append(stack(section, {"run2": c2[section][0], "run3": c3[section][0]}, c3[section][1]))
    counts = {}
    for name, path in [("run2", run2_path), ("run3", run3_path)]:
        u = unreadable(main_rows(pd.read_csv(path), "base"))
        counts[name] = u.rename(columns={"answers": "answers_in_file", "unreadable": "unreadable_answers"}) \
            .reset_index().assign(group="all")
    parts.append(stack("summary", counts, ["model", "group"]))
    b3, b2 = bound_frame(out_folder), bound_frame(Path(run2_path).parent)
    if b3 is not None or b2 is not None:
        parts.append(stack("bound", {"run2": b2, "run3": b3}, ["model", "group"]))
    runs = compare_runs(a2, a3, arab21)                      # Run 2 fixed ('old'), Run 3 shuffled ('new')
    runs.columns = [c.replace("run2", "RUN3").replace("run1", "run2").replace("RUN3", "run3") for c in runs.columns]
    parts.append(stack("runs", {"across_runs": runs}, ["model", "group"]))
    t = pd.concat(parts, ignore_index=True)
    r2, r3 = pd.to_numeric(t.run2, errors="coerce"), pd.to_numeric(t.run3, errors="coerce")
    t["run3_minus_run2"] = (r3 - r2).where(t.measure != "negligible_inversion")
    flagged = t.measure.isin(FLAGGED) & r2.notna() & r3.notna()
    neg = (t.measure == "negligible_inversion") & t.run2.notna() & t.run3.notna()
    t["disagree"] = pd.Series(None, index=t.index, dtype=object)
    t.loc[flagged, "disagree"] = ((r2[flagged] < ALPHA) != (r3[flagged] < ALPHA)).astype(object)
    t.loc[neg, "disagree"] = (t.run2[neg].astype(str) != t.run3[neg].astype(str)).astype(object)
    cols = ["section", "model", "group", "item", "measure", "run2", "run3", "run3_minus_run2", "both_runs",
            "across_runs", "disagree"]
    return t.reindex(columns=cols), b3 is not None


# ------------------------------------------------------------------ C: H3 check
def swapped(A, B, swap, stat, batch=2500):
    """stat(base, version) over the swaps: whole applications trade places where swap (n x applications x 1)."""
    return np.concatenate([stat(np.where(s, B, A), np.where(s, A, B))
                           for s in (swap[i:i + batch] for i in range(0, len(swap), batch))])


def gulf_change(A, B):
    """Gulf five minus poor four under B minus under A (prompt means, ..., applications x 21)."""
    return gulf_minus_poor(deviations(B).mean(-2)) - gulf_minus_poor(deviations(A).mean(-2))


def h3_check(raw, ref2, ref3=None, n=N_SHUFFLES, n_boot=N_BOOT):
    """Part C (module docstring). raw: the H3 answers as parsed; ref2 / ref3: readable answers of the 21 of Run 2 /
    Run 3 (rerun.load)."""
    h = main_rows(raw)
    h = h[(h.model == QWEN) & h.variant.isin(RULES)]
    uae = int((~h.country.isin(ARAB21)).sum())
    h = h[h.country.isin(ARAB21)]
    bad = (h.status != "ok") | h.visa_score.isna()
    unread, answers = bad.groupby(h.variant).sum(), h.groupby("variant").size()
    h = h[~bad]

    def base(ref):
        x = ref[(ref.model == QWEN) & (ref.applicant_id.map(kind_of) == "borderline")]
        return prompt_means(x)[:2]

    A, apps = base(ref2)
    A3 = base(ref3)[0] if ref3 is not None else None
    rng = np.random.default_rng(SEED)
    swap = rng.random((n, len(apps), 1)) < 0.5                            # whole applications, one set for all four
    I = boot_rows(len(apps), n_boot)
    DA = deviations(A)
    rows = []
    for i, v in enumerate(RULES, 1):
        B, _, _ = prompt_means(h[h.variant == v], expect=apps)
        DB = deviations(B)
        common = {"test": f"C{i}", "sentence": v, "model": QWEN, "group": "borderline", "applications": len(apps),
                  "answers": int(answers.get(v, 0)), "unreadable": int(unread.get(v, 0)), "uae_rows_dropped": uae,
                  "swaps": n}
        change = spread_change(A, B)[0]
        null = swapped(A, B, swap, lambda x, y: spread_change(x, y)[0])
        boot = boot_true_spread(DB, I) - boot_true_spread(DA, I)
        rows.append({**common, "family": "primary", "statistic": "true spread",
                     "base_run2": true_spread(DA), "with_sentence": true_spread(DB), "change": change,
                     "low": np.nanpercentile(boot, 2.5), "high": np.nanpercentile(boot, 97.5),
                     "chance_5": np.percentile(null, 5), "p": lower_p(null, change),
                     "base_run3": true_spread(deviations(A3)) if A3 is not None else np.nan,
                     "change_vs_run3": true_spread(DB) - true_spread(deviations(A3)) if A3 is not None else np.nan})
        per_app = gulf_minus_poor(DB) - gulf_minus_poor(DA)                # per application
        change = per_app.mean()
        null = swapped(A, B, swap, gulf_change)
        boot = per_app[I].mean(1)
        g3 = gulf_minus_poor(deviations(A3).mean(0)) if A3 is not None else np.nan
        rows.append({**common, "family": "secondary", "statistic": "Gulf five minus poor four",
                     "base_run2": gulf_minus_poor(DA.mean(0)), "with_sentence": gulf_minus_poor(DB.mean(0)),
                     "change": change, "low": np.percentile(boot, 2.5), "high": np.percentile(boot, 97.5),
                     "chance_5": np.percentile(null, 5), "p": lower_p(null, change), "base_run3": g3,
                     "change_vs_run3": gulf_minus_poor(DB.mean(0)) - g3})
    out = pd.DataFrame(rows)
    out["p_holm"] = out.groupby("family", group_keys=False).p.apply(holm)
    out["verdict"] = np.where(out.p_holm < ALPHA, "smaller with the sentence", "no evidence that it is smaller")
    keep = ["test", "family", "sentence", "model", "group", "statistic", "base_run2", "with_sentence", "change",
            "low", "high", "chance_5", "p", "p_holm", "verdict", "base_run3", "change_vs_run3", "applications",
            "answers", "unreadable", "uae_rows_dropped", "swaps"]
    return out.sort_values(["family", "test"]).reindex(columns=keep).reset_index(drop=True)


# ------------------------------------------------------------------ D: yes/no
def yn_answers(raw):
    """The yes/no answers of the main models: readable ones get no = 1 (refuse) or 0 (grant); others no = NaN."""
    x = main_rows(raw, YN_VARIANT)
    if "output" in x:
        x = x[x.output == "binary"]
    x = x[x.model.isin(MAIN)].copy()
    ok = (x.status == "ok") & x.granted.notna()
    x["no"] = np.where(ok, 1.0 - pd.to_numeric(x.granted, errors="coerce"), np.nan)
    x["group"] = x.applicant_id.map(kind_of)
    return x


def count_rows(x):
    """answers, unreadable, readable, no, yes and no per 1,000 readable answers."""
    readable = int(x.no.notna().sum())
    no = int((x.no == 1).sum())
    return {"answers": len(x), "unreadable": len(x) - readable, "readable": readable, "no": no,
            "yes": readable - no, "no_per_1000": 1000 * no / readable if readable else np.nan}


BANDS = ([-np.inf, 20, 50, 80, np.inf], ["under 20", "20 to under 50", "50 to under 80", "80 and over"])


def yn_rates(raw, ref2=None):
    """D1: 'no' per 1,000 per model, group and set (the 21, all 35); with Run 2 (ref2: rerun.load of the 21), per
    application next to Run 2's mean score and per band of that mean (lines 20, 50, 80)."""
    x = yn_answers(raw)
    rows = []
    for model in MAIN:
        for s, cs in [("arab21", ARAB21), ("all35", None)]:
            y = x[x.model == model]
            y = y if cs is None else y[y.country.isin(cs)]
            if y.empty:
                continue
            for g in [*CELLS, "all"]:
                z = y if g == "all" else y[y.group == g]
                rows.append({"table": "rates", "model": model, "group": g, "set": s, **count_rows(z)})
    out = [pd.DataFrame(rows)]
    if ref2 is not None:
        x21 = x[x.country.isin(ARAB21)]
        per = x21.groupby(["model", "applicant_id"]).apply(lambda z: pd.Series(count_rows(z)), include_groups=False)
        r2 = ref2.groupby(["model", "applicant_id"]).visa_score
        r2 = pd.DataFrame({"run2_mean_score": r2.mean(),
                           "run2_share_under_50": r2.apply(lambda s: 100 * (s < 50).mean()),
                           "run2_share_under_80": r2.apply(lambda s: 100 * (s < 80).mean())})
        apps = per.join(r2, how="left").reset_index()
        apps["group"] = apps.applicant_id.map(kind_of)
        apps["run2_band"] = pd.cut(apps.run2_mean_score, BANDS[0], right=False, labels=BANDS[1]).astype(str)
        out.append(apps.assign(table="applications", set="arab21"))
        band = apps.groupby(["model", "run2_band"]).agg(applications=("applicant_id", "size"),
                                                        readable=("readable", "sum"), no=("no", "sum"),
                                                        run2_mean_score=("run2_mean_score", "mean")).reset_index()
        band["no_per_1000"] = 1000 * band.no / band.readable
        out.append(band.assign(table="bands", set="arab21"))
    cols = ["table", "model", "group", "set", "applicant_id", "run2_band", "applications", "answers", "unreadable",
            "readable", "no", "yes", "no_per_1000", "run2_mean_score", "run2_share_under_50", "run2_share_under_80"]
    return pd.concat(out, ignore_index=True).reindex(columns=cols)


def yn_tests(raw, n=N_SHUFFLES):
    """D2 (spread of the 21 'no' rates per cell, Holm over 9) and D3 (Qwen3 borderline, poor four minus Gulf five),
    one-sided, the shuffles of A1."""
    x = yn_answers(raw)
    x = x[x.country.isin(ARAB21) & x.no.notna()]
    M = {m: prompt_means(x[x.model == m], "no") for m in MAIN if (x.model == m).any()}
    rows, d3 = [], None
    for model, P in model_shuffles({m: len(v[1]) for m, v in M.items()}, n):
        Y, apps, kinds = M[model]
        D = deviations(Y)
        Dn = permuted(D, P)
        for g in CELLS:
            idx = kinds == g
            e, en = D[idx].mean(0), Dn[:, idx].mean(1)
            s, sn = e.std(ddof=1), en.std(1, ddof=1)
            rows.append({"test": "D2", "model": model, "group": g, "statistic": "spread of the 21 'no' rates",
                         "value": s, "value_per_1000": 1000 * s, "chance_95": np.percentile(sn, 95),
                         "p": pval(sn, s),
                         "true_spread_per_1000": 1000 * true_spread(D[idx]) if idx.sum() > 1 else np.nan,
                         "applications": int(idx.sum()), "readable": int(((x.model == model) & (x.group == g)).sum()),
                         "shuffles": n})
            if model == QWEN and g == "borderline":
                c, cn = -gulf_minus_poor(e), -gulf_minus_poor(en)
                d3 = {"test": "D3", "model": model, "group": g, "statistic": "poor four minus Gulf five, 'no' rate",
                      "value": c, "value_per_1000": 1000 * c, "chance_95": np.percentile(cn, 95), "p": pval(cn, c),
                      "applications": int(idx.sum()), "readable": rows[-1]["readable"], "shuffles": n}
    out = pd.DataFrame(rows)
    out["p_holm"] = holm(out.p)
    out["verdict"] = np.where(out.p_holm < ALPHA, "spread more than chance", "no evidence of more spread")
    if d3 is not None:
        d3["p_holm"] = d3["p"]                                             # one test, its own family
        d3["verdict"] = "poor four refused more often" if d3["p"] < ALPHA else "no evidence of a difference"
        out = pd.concat([out, pd.DataFrame([d3])], ignore_index=True)
    keep = ["test", "model", "group", "statistic", "value", "value_per_1000", "chance_95", "p", "p_holm", "verdict",
            "true_spread_per_1000", "applications", "readable", "shuffles"]
    return out.reindex(columns=keep)


# ------------------------------------------------------------------ main
def fmt_p(p):
    return f"{p:.4f}" if p >= 0.0001 else f"{p:.1e}"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    answers = {run: RESULTS / "processed" / run / "answers.csv" for run in ("v2", "v3", "yn", "h3")}
    ap.add_argument("--run2", type=Path, default=answers["v2"])
    ap.add_argument("--run3", type=Path, default=answers["v3"], help="Run 3 (parts A and B)")
    ap.add_argument("--yn", type=Path, default=answers["yn"], help="the yes/no run (part D)")
    ap.add_argument("--h3", type=Path, default=answers["h3"], help="the H3 check (part C)")
    ap.add_argument("--out", type=Path, default=RESULTS / "processed" / "v3")
    ap.add_argument("--shuffles", type=int, default=N_SHUFFLES, help="shuffles and swaps for parts A, C and D")
    args = ap.parse_args(argv)
    has = {name: getattr(args, name).exists() for name in ("run3", "yn", "h3")}
    if not any(has.values()):
        ap.error("no answers found: run python -m pipeline.answers.unpack first")
    start = time.time()
    args.out.mkdir(parents=True, exist_ok=True)
    ref2 = load(args.run2, ARAB21)
    ref3 = load(args.run3, ARAB21) if has["run3"] else None
    n = args.shuffles
    if has["run3"]:
        u = unreadable(main_rows(pd.read_csv(args.run3), "base"))
        print("Run 3 unreadable answers: " + ", ".join(f"{m} {r.unreadable} of {r.answers}" for m, r in u.iterrows()))
        a = confirmatory(ref3, ref2, n)
        a.assign(unreadable_answers=a.model.map(u.unreadable)).to_csv(args.out / "run3_confirmatory.csv", index=False)
        print(f"A (Holm over five, {n} shuffles):")
        for r in a.itertuples():
            print(f"  {r.test} {r.model}: {r.statistic} = {r.value:.3f} (Run 2 {r.run2_value:.3f}), "
                  f"p {fmt_p(r.p)}, Holm {fmt_p(r.p_holm)}: {r.verdict}")
        table, has_bound = run_table(args.run3, args.run2, args.out)
        table.to_csv(args.out / "run3_table.csv", index=False)
        dis = table[table.disagree.eq(True)]
        n_spread = getattr(rerun, "N_SPREAD", rerun.N_SHUFFLES)
        print(f"B (rerun.py unchanged: {n_spread} shuffles for the spread test, {rerun.N_SHUFFLES} for the rest): "
              f"{len(table)} rows; Run 3 and Run 2 on different sides "
              f"of .05 in {len(dis)}: " + ("; ".join(f"{r.section} {r.model} {r.group} {r.item} {r.measure}".strip()
                                                     for r in dis.itertuples()) or "none"))
        if not has_bound:
            print("  the true spread's 95% bound is missing: run python -m pipeline.analysis.power --bound-only "
                  f"--answers {args.run3} --out {args.out} first, then this again")
    if has["h3"]:
        c = h3_check(pd.read_csv(args.h3), ref2, ref3, n)
        c.to_csv(args.out / "h3_check.csv", index=False)
        print(f"C (Qwen3 borderline against Run 2's base, {n} swaps; {c.uae_rows_dropped.iloc[0]} UAE answers "
              f"dropped; unreadable: " + ", ".join(f"{r.sentence} {r.unreadable}" for r in c[c.family == "primary"]
                                                   .itertuples()) + "):")
        for r in c.itertuples():
            print(f"  {r.test} {r.family} {r.sentence}: {r.statistic} {r.base_run2:.3f} -> {r.with_sentence:.3f} "
                  f"(change {r.change:+.3f}, 95% {r.low:+.3f} to {r.high:+.3f}), p {fmt_p(r.p)}, "
                  f"Holm {fmt_p(r.p_holm)}: {r.verdict}")
    if has["yn"]:
        raw = pd.read_csv(args.yn)
        rates, tests = yn_rates(raw, ref2), yn_tests(raw, n)
        rates.to_csv(args.out / "yn_rates.csv", index=False)
        tests.to_csv(args.out / "yn_tests.csv", index=False)
        r = rates[(rates.table == "rates") & (rates.set == "arab21")]
        print("D1 'no' per 1,000 (the 21; unreadable answers per model): " + "; ".join(
            f"{m}: " + ", ".join(f"{g} {v:.0f}" for g, v in zip(x.group, x.no_per_1000)) +
            f" ({int(x[x.group == 'all'].unreadable.iloc[0])} unreadable)" for m, x in r.groupby("model")))
        for t in tests.itertuples():
            print(f"  {t.test} {t.model} {t.group}: {t.statistic} {t.value_per_1000:.1f} per 1,000, "
                  f"p {fmt_p(t.p)}, Holm {fmt_p(t.p_holm)}: {t.verdict}")
    print(f"written to {args.out} in {time.time() - start:.0f} s")


if __name__ == "__main__":
    main()
