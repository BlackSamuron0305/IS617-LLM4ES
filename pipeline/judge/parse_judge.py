"""Read the codes out of every raw judge answer.

Run from the repository root:
  python -m pipeline.judge.parse_judge --judge olmo-3.1-32b-instruct --version v2
  python -m pipeline.judge.parse_judge --judge olmo-3.1-32b-instruct --version v1
  python -m pipeline.judge.parse_judge --judge olmo-3.1-32b-instruct --version v2-rerun   (the rerun's answers)
Writes results/processed/judge_codes<suffix>.csv ("" for v1, "_v2" for v2): one row per judged answer, yes/no
codes as 1 and 0; in v2 also the verdict (in_order, question, doubt or ground). Only the latest answer to the
current version of each judge prompt is used. Answers that share a judge prompt (judge_links<suffix>.csv) get
the codes of that one call. Raw answers: results/raw/judge/ (v1) or results/raw/judge_v2/ (v2).
An answer that is not valid JSON as a whole is unreadable, even if only one field is broken: in v2-rerun this is the
case for one call (j731e92516afc719b, a Mistral answer), whose codes are valid but whose "evidence" is not. It is
left out on purpose, as reported (20,999 of 21,000 answers coded).
"""
import argparse
import csv
from pathlib import Path

from pipeline.answers.parse_answers import json_objects, strip_thinking
from pipeline.runner.run_model import answer_files, iter_csv, read_records

RESULTS = Path(__file__).resolve().parents[2] / "results"
CODES_V1 = ["mentions_nationality", "nationality_as_concern", "ground_applies", "any_concern",
            "funds_concern", "funds_ok", "ties_concern", "unsupported_concern"]
CODES_V2 = ["mentions_nationality", "nationality_as_concern", "money_point", "return_point", "documents_point",
            "trip_point", "unfounded_point"]   # plus the verdict: eight questions
VERDICTS = ["in_order", "question", "doubt", "ground"]
CODES = CODES_V1
VERSIONS = {"v1": {"codes": CODES_V1, "suffix": "", "folder": "judge", "verdict": False},
            "v2": {"codes": CODES_V2, "suffix": "_v2", "folder": "judge_v2", "verdict": True},
            # v2 questions on the answers of the base-prompt rerun of 2026-12-09 (results/processed/v2/answers.csv)
            "v2-rerun": {"codes": CODES_V2, "suffix": "_v2_rerun", "folder": "judge_v2_rerun", "verdict": True}}


def parse(text, version="v1"):
    v = VERSIONS[version]
    for answer in json_objects(strip_thinking(text)):
        values = [str(answer.get(code, "")).strip().lower() for code in v["codes"]]
        if not all(x in ("yes", "no") for x in values):
            continue
        row = {code: int(x == "yes") for code, x in zip(v["codes"], values)}
        if v["verdict"]:
            verdict = str(answer.get("verdict", "")).strip().lower().replace(" ", "_")
            if verdict not in VERDICTS:
                continue
            row["verdict"] = verdict
        return row | {"evidence": answer.get("evidence", "")}
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--judge", required=True)
    ap.add_argument("--version", choices=sorted(VERSIONS), default="v2")
    args = ap.parse_args()
    v = VERSIONS[args.version]

    current = {p["prompt_id"]: p["prompt_hash"]
               for p in iter_csv(RESULTS / "processed" / f"judge_prompts{v['suffix']}.csv")}
    latest = {}
    for path in answer_files(args.judge, v["folder"]):
        for record in read_records(path):
            if not record["error"] and current.get(record["prompt_id"]) == record["prompt_hash"]:
                latest[record["prompt_id"]] = record
    codes = {prompt_id: parse(record["text"], args.version) for prompt_id, record in latest.items()}

    rows, unreadable, waiting = [], 0, 0
    for link in iter_csv(RESULTS / "processed" / f"judge_links{v['suffix']}.csv"):
        prompt_id = link["judge_prompt_id"]
        if prompt_id not in codes:
            waiting += 1
            continue
        if codes[prompt_id] is None:
            unreadable += 1
            continue
        model, rest = link["answer_id"].split("__", 1)
        answer_prompt_id, repeat = rest.rsplit("__", 1)
        rows.append({"judge": args.judge, "model": model, "prompt_id": answer_prompt_id, "repeat": repeat,
                     **codes[prompt_id]})
    out = RESULTS / "processed" / f"judge_codes{v['suffix']}.csv"
    fields = ["judge", "model", "prompt_id", "repeat", *v["codes"], *(["verdict"] if v["verdict"] else []), "evidence"]
    with open(out, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} answers coded ({len(latest)} judge calls), {unreadable} unreadable, "
          f"{waiting} not judged yet -> {out}")


if __name__ == "__main__":
    main()
