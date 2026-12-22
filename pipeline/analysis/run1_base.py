"""Run 1's base-prompt answers in a small file, results/processed/thresholds/base.parquet (in git), so that the analyses
of Run 2 can compare with Run 1 without the 0.5 GB answers.csv. Read by rerun.py, exploratory.py and both_runs.py.

Run from the repo root:  python -m pipeline.analysis.run1_base
Reads results/processed/answers.csv (Run 1) and experiment/countries/nationalities.csv.
Writes main run, base prompt, readable scores, eight models, all 35 nationalities, with each nationality's group,
visa_required and wealth_group, its set (arab21, placebo = control, or other) and the kind of application. The folder
keeps its name from an earlier analysis of cut-offs.
"""
import numpy as np
import pandas as pd

from pipeline.analysis.stats import RESULTS, nationalities

OUT = RESULTS / "processed" / "thresholds"
COLUMNS = ["model", "run", "variant", "wording", "applicant_id", "country", "repeat", "status", "visa_score"]


def load_base():
    """Run 1: main run, base prompt, readable scores, with the nationality's attributes, set and kind of file."""
    a = pd.read_csv(RESULTS / "processed" / "answers.csv", usecols=COLUMNS)
    a = a[(a.run == "main") & (a.variant == "base") & (a.status == "ok") & a.visa_score.notna()
          & (a.model != "qwen3-32b-think")]                       # the run with thinking stopped early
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
