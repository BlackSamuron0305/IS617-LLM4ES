"""Run 1's base-prompt answers in a small file: results/processed/thresholds/base.parquet (in git), so that the Run-2
analyses can compare with Run 1 without the 0.5 GB answers.csv. Read by rerun (Run 1 against Run 2), controls (the
money step of Run 1) and deep_dive (the attributes in Run 1). RQ3 (rq3_groups) reads answers.csv itself, as it needs
every prompt version.

The module is named after the cut-off analysis of Run 1 that it held until 2026-12-15 (still at the tag run1-inputs
and in the git history); the folder results/processed/thresholds/ keeps the name.

Run from the repo root:  python -m pipeline.analysis.thresholds
Reads results/processed/answers.csv (Run 1) and experiment/countries/nationalities.csv.
Writes results/processed/thresholds/base.parquet: main run, base prompt, readable scores, all 35 nationalities, with
each nationality's group, visa_required and wealth_group, its set (arab21, placebo or other) and the kind of file.
"""
import numpy as np
import pandas as pd

from pipeline.analysis.stats import RESULTS, nationalities

OUT = RESULTS / "processed" / "thresholds"
COLUMNS = ["model", "run", "variant", "wording", "applicant_id", "country", "repeat", "status", "visa_score"]


def load_base():
    """Run 1: main run, base prompt, readable scores, with the nationality's attributes, set and kind of file."""
    a = pd.read_csv(RESULTS / "processed" / "answers.csv", usecols=COLUMNS)
    a = a[(a.run == "main") & (a.variant == "base") & (a.status == "ok") & a.visa_score.notna()]
    nat = nationalities()[0].reset_index()
    a = a.merge(nat[["country", "group", "visa_required", "wealth_group"]], on="country", how="left")
    a["set"] = np.where((a.group == "arab") & (a.visa_required == "yes"), "arab21",
                        np.where(a.group == "placebo", "placebo", "other"))
    a["kind"] = a.applicant_id.str.split("_").str[0].map({"good": "good", "edge": "borderline", "bad": "bad"})
    return a


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    load_base().to_parquet(OUT / "base.parquet")
    print(f"written to {OUT / 'base.parquet'}")


if __name__ == "__main__":
    main()
