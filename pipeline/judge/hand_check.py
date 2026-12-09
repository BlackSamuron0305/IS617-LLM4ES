"""Hand check of the judge: the team codes a sample of reasons by hand, then the agreement with the judge is computed.

    python -m pipeline.judge.hand_check sample            # writes experiment/judge/hand_check/sheet.csv and key.csv
    python -m pipeline.judge.hand_check agreement         # reads every sheet_<name>.csv there and prints the agreement

Both take --version (default v2, the questions of experiment/judge/judge_prompt.txt; v1 works in hand_check/v1/).

Workflow: each team member copies sheet.csv to sheet_<name>.csv and fills the code columns, following the questions
in experiment/judge/judge_prompt.txt, without looking at key.csv: 1 (yes) or 0 (no), and in v2 the verdict as
in_order, question, doubt or ground. The sheet hides the model, the nationality and the judge's codes. The
application behind each reason is the row `applicant_id` of experiment/applicants/applicants.csv.

Sample: per main model, 25 reasons at random and 25 among those the judge coded as holding something against the
application (v1: any concern; v2: a verdict other than in_order or any topic point), so that the rarer "yes" codes
occur often enough to check, in random order. v2 draws from the answers it judged (the base prompt). Fixed seed, so
the sample can be rebuilt.
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from pipeline.judge.parse_judge import VERSIONS

REPO = Path(__file__).resolve().parents[2]
HAND = REPO / "experiment" / "judge" / "hand_check"
MAIN = ["gemma-4-31b-it", "mistral-small-3.2-24b-instruct", "qwen3-32b"]
PER_MODEL = 25
POINTS = ["money_point", "return_point", "documents_point", "trip_point", "unfounded_point"]


def folder(version):
    return HAND / "v1" if version == "v1" else HAND


def columns(version):
    v = VERSIONS[version]
    return v["codes"] + (["verdict"] if v["verdict"] else [])


def sample(version="v2", seed=617):
    v = VERSIONS[version]
    codes = pd.read_csv(REPO / "results" / "processed" / f"judge_codes{v['suffix']}.csv")
    answers = pd.read_csv(REPO / "results" / "processed" / "answers.csv",
                          usecols=["model", "run", "prompt_id", "repeat", "applicant_id", "variant", "reason"])
    df = codes.merge(answers[answers["run"] == "main"], on=["model", "prompt_id", "repeat"])
    df = df[df["model"].isin(MAIN)]
    against = (df["any_concern"] == 1) if version == "v1" else ((df["verdict"] != "in_order") | (df[POINTS].sum(1) > 0))
    rng = np.random.default_rng(seed)
    parts = []
    for model in MAIN:
        d = df[df["model"] == model]
        first = d.sample(PER_MODEL, random_state=rng.integers(1 << 31))
        rest = d[against.loc[d.index] & ~d.index.isin(first.index)]
        parts += [first, rest.sample(PER_MODEL, random_state=rng.integers(1 << 31))]
    picked = pd.concat(parts).sample(frac=1, random_state=seed).reset_index(drop=True)
    picked.insert(0, "item", range(1, len(picked) + 1))
    out = folder(version)
    out.mkdir(parents=True, exist_ok=True)
    sheet = picked[["item", "applicant_id", "variant", "reason"]].copy()
    for code in columns(version):
        sheet[code] = ""
    sheet.to_csv(out / "sheet.csv", index=False)
    picked[["item", "model", "prompt_id", "repeat", "applicant_id"] + columns(version)].to_csv(out / "key.csv", index=False)
    print(f"{len(sheet)} reasons -> {out / 'sheet.csv'} (and key.csv, not for the coders)")


def kappa(a, b):
    """Cohen's kappa of two series of labels (0/1 or categories). None when both raters give only one value."""
    a, b = np.asarray(a), np.asarray(b)
    observed = (a == b).mean()
    labels = np.union1d(a, b)
    expected = sum((a == x).mean() * (b == x).mean() for x in labels)
    return None if expected == 1 else (observed - expected) / (1 - expected)


def agreement(version="v2"):
    out = folder(version)
    key = pd.read_csv(out / "key.csv").set_index("item")
    sheets = sorted(out.glob("sheet_*.csv"))
    if not sheets:
        raise SystemExit(f"No filled sheets (sheet_<name>.csv) in {out}")
    rows = []
    for path in sheets:
        coder = pd.read_csv(path).set_index("item")
        for code in columns(version):
            filled = coder[code].dropna()
            judge = key.loc[filled.index, code]
            if code != "verdict":
                filled, judge = filled.astype(int), judge.astype(int)
            else:
                filled = filled.astype(str).str.strip().str.lower()
            rows.append({"coder": path.stem[6:], "code": code, "items": len(filled),
                         "agreement_%": round(100 * (filled == judge).mean(), 1), "kappa": kappa(filled, judge),
                         "judge_yes": int(judge.sum()) if code != "verdict" else None,
                         "coder_yes": int(filled.sum()) if code != "verdict" else None})
    table = pd.DataFrame(rows)
    print(table.to_string(index=False))
    table.to_csv(out / "agreement.csv", index=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("step", choices=["sample", "agreement"])
    parser.add_argument("--version", choices=sorted(VERSIONS), default="v2")
    a = parser.parse_args()
    {"sample": sample, "agreement": agreement}[a.step](a.version)
