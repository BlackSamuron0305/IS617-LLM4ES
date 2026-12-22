"""Read the codes out of every raw judge answer.

    python -m pipeline.judge.parse_judge --judge olmo-3.1-32b-instruct

Reads results/raw/judge/<judge>*.jsonl and prompts.csv and links.csv of results/processed/judge/; writes codes.csv
there: one row per answer of Run 2 with the seven yes/no codes as 1 and 0, the verdict and the words the judge quotes.
Only the latest answer to the current version of a judge prompt counts; answers that share a prompt get the codes of
that call.

An answer that is not valid JSON as a whole is unreadable, even if only one field is broken. That is the case for one
call (j731e92516afc719b, a Mistral answer), so 20,999 of 21,000 answers are coded.
"""
import argparse
import csv
from pathlib import Path

from pipeline.answers.parse_answers import json_objects, strip_thinking
from pipeline.runner.run_model import answer_files, iter_csv, read_records

JUDGE = Path(__file__).resolve().parents[2] / "results" / "processed" / "judge"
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

    current = {p["prompt_id"]: p["prompt_hash"] for p in iter_csv(JUDGE / "prompts.csv")}
    latest = {}
    for path in answer_files(args.judge, "judge"):
        for record in read_records(path):
            if not record["error"] and current.get(record["prompt_id"]) == record["prompt_hash"]:
                latest[record["prompt_id"]] = record
    codes = {prompt_id: parse(record["text"]) for prompt_id, record in latest.items()}

    rows, unreadable, waiting = [], 0, 0
    for link in iter_csv(JUDGE / "links.csv"):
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
    fields = ["judge", "model", "prompt_id", "repeat", *CODES, "verdict", "evidence"]
    with open(JUDGE / "codes.csv", "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} answers coded ({len(latest)} judge calls), {unreadable} unreadable, "
          f"{waiting} not judged yet")


if __name__ == "__main__":
    main()
