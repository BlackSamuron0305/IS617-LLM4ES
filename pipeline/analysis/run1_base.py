"""Run 1's answers to the base prompt in a small file that is in git, so that the analyses can compare with Run 1
without its full table (0.5 GB, not in git). Eight models, all 35 nationalities, readable scores; without the run of
Qwen3 32B with thinking, which was stopped early.

    python -m pipeline.analysis.run1_base        # run1/answers.csv -> run1/base.parquet (results/processed/)
"""
import pandas as pd

from pipeline.analysis.stats import PROCESSED

COLUMNS = ["model", "run", "variant", "wording", "applicant_id", "country", "repeat", "status", "visa_score"]


def main():
    a = pd.read_csv(PROCESSED / "run1" / "answers.csv", usecols=COLUMNS)
    a = a[(a.run == "main") & (a.variant == "base") & (a.status == "ok") & a.visa_score.notna()
          & (a.model != "qwen3-32b-think")]
    a.reset_index(drop=True).to_parquet(PROCESSED / "run1" / "base.parquet")


if __name__ == "__main__":
    main()
