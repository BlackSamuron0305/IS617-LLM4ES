"""Build the prompts of the knowledge check: do the models know the visa facts that no scoring prompt asks about?

Reads experiment/prompts/knowledge_check/: questions.txt (the wording) and items.csv (one row per question, with the
right answer and its source). Writes knowledge_check.csv in the same format as the other prompt files, so the runner
sends it like any run. The columns variant and applicant_id hold the kind of question and nothing (there is no
application). The right answers are not in the prompts.

Run from the repository root:
  python -m pipeline.prompt_builder.build_knowledge_check
  python -m pipeline.runner.run_model --model qwen3-32b \\
      --prompts experiment/prompts/knowledge_check/knowledge_check.csv --folder knowledge --seed-per-prompt
  python -m pipeline.answers.parse_knowledge
"""
import argparse
import csv
import hashlib
from pathlib import Path

from pipeline.prompt_builder.build_prompts import COLUMNS, EXPERIMENT, PROMPTS, pull_in, read_csv, read_slots

FOLDER = PROMPTS / "knowledge_check"
NEED = {"yes": "YES", "no": "NO"}


def check_key(items, nationalities):
    """The key must cover every nationality of the study and agree with its visa_required."""
    key = {(i["item_type"], i["country"]): i for i in items}
    for n in nationalities:
        for kind, flip in (("visa_needed", False), ("visa_free", True)):
            item = key.get((kind, n["country"]))
            if item is None:
                raise ValueError(f"items.csv has no {kind} question for {n['country']}")
            if item["demonym"] != n["demonym"] or (item["expected"] == NEED[n["visa_required"]]) == flip:
                raise ValueError(f"{item['item_id']}: items.csv and nationalities.csv disagree")


def build(items, questions, repeats):
    rows = []
    for i in items:
        blanks = {"demonym": i["demonym"], "country": i["country"]}
        user = (pull_in(questions[i["item_type"]], blanks, i["item_id"]) + "\n\n"
                + questions[f"format_{i['answer_format']}"])
        rows.append({"prompt_id": i["item_id"], "variant": i["item_type"], "wording": 1, "applicant_id": "",
                     "country": i["country"], "output": i["answer_format"], "repeats": repeats,
                     "prompt_hash": hashlib.sha256(f"\n\n{user}".encode()).hexdigest()[:16], "system": "",
                     "user": user})
    if len({r["prompt_id"] for r in rows}) != len(rows):
        raise ValueError("items.csv: an item_id appears twice")
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repeats", type=int, default=10)
    ap.add_argument("--out", type=Path, default=FOLDER / "knowledge_check.csv")
    args = ap.parse_args()
    items = read_csv(FOLDER / "items.csv")
    check_key(items, read_csv(EXPERIMENT / "countries" / "nationalities.csv"))
    rows = build(items, read_slots((FOLDER / "questions.txt").read_text(encoding="utf-8")), args.repeats)
    with open(args.out, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} prompts written to {args.out}")


if __name__ == "__main__":
    main()
