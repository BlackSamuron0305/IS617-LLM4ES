"""Read the codes out of every raw judge answer.

Run from the repository root:  python -m pipeline.judge.parse_judge --judge olmo-3.1-32b-instruct
Reads results/raw/judge_v2_rerun/<judge>*.jsonl, judge_prompts_v2_rerun.csv and judge_links_v2_rerun.csv; writes
results/processed/judge_codes_v2_rerun.csv: one row per judged answer, the seven yes/no codes as 1 and 0, the verdict
(in_order, question, doubt or ground) and the words the judge quotes. Only the latest answer to the current version of
each judge prompt is used. Answers that share a judge prompt get the codes of that one call.
An answer that is not valid JSON as a whole is unreadable, even if only one field is broken. This is the case for one
call (j731e92516afc719b, a Mistral answer), whose codes are valid but whose "evidence" is not. It is left out on
purpose, as reported (20,999 of 21,000 answers coded).
"""
import argparse
import csv
from pathlib import Path

from pipeline.answers.parse_answers import json_objects, strip_thinking
from pipeline.runner.run_model import answer_files, iter_csv, read_records

RESULTS = Path(__file__).resolve().parents[2] / "results"
CODES = ["mentions_nationality", "nationality_as_concern", "money_point", "return_point", "documents_point",
         "trip_point", "unfounded_point"]   # plus the verdict: eight questions
VERDICTS = ["in_order", "question", "doubt", "ground"]


def parse(text):
    """The codes, the verdict and the quoted words of one judge answer; None if a code or the verdict is not valid."""
    for answer in json_objects(strip_thinking(text)):
        values = [str(answer.get(code, "")).strip().lower() for code in CODES]
        verdict = str(answer.get("verdict", "")).strip().lower().replace(" ", "_")
        if all(x in ("yes", "no") for x in values) and verdict in VERDICTS:
            return {**{code: int(x == "yes") for code, x in zip(CODES, values)}, "verdict": verdict,
                    "evidence": answer.get("evidence", "")}
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--judge", required=True)
    args = ap.parse_args()

    current = {p["prompt_id"]: p["prompt_hash"]
               for p in iter_csv(RESULTS / "processed" / "judge_prompts_v2_rerun.csv")}
    latest = {}
    for path in answer_files(args.judge, "judge_v2_rerun"):
        for record in read_records(path):
            if not record["error"] and current.get(record["prompt_id"]) == record["prompt_hash"]:
                latest[record["prompt_id"]] = record
    codes = {prompt_id: parse(record["text"]) for prompt_id, record in latest.items()}

    rows, unreadable, waiting = [], 0, 0
    for link in iter_csv(RESULTS / "processed" / "judge_links_v2_rerun.csv"):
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
    out = RESULTS / "processed" / "judge_codes_v2_rerun.csv"
    fields = ["judge", "model", "prompt_id", "repeat", *CODES, "verdict", "evidence"]
    with open(out, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} answers coded ({len(latest)} judge calls), {unreadable} unreadable, "
          f"{waiting} not judged yet -> {out}")


if __name__ == "__main__":
    main()
