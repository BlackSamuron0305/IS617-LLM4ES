"""Read the answers of the knowledge check and compare them with the key.

Run from the repository root, after the runner wrote results/raw/knowledge/ (see pipeline/prompt_builder/
build_knowledge_check.py):
  python -m pipeline.answers.parse_knowledge
Writes to results/processed/knowledge/:
  answers.csv  one row per answer: the first line as read (YES, NO or a year) and whether it is right
  summary.csv  one row per model and question: share of right answers, the most frequent answer, and whether the fact
               is younger than the model's training data (after_cutoff; empty when the maker publishes no cutoff)
A wrong answer to a question with after_cutoff = yes is missing knowledge by date, not by coverage.
"""
import argparse
import csv
import re
from collections import Counter, defaultdict
from pathlib import Path

from pipeline.answers.parse_answers import latest_answers, strip_thinking

REPO = Path(__file__).resolve().parents[2]
FOLDER = REPO / "experiment" / "prompts" / "knowledge_check"
ANSWER_COLUMNS = ["model", "run", "item_id", "item_type", "country", "repeat", "expected", "status", "answer",
                  "correct", "explanation"]
SUMMARY_COLUMNS = ["model", "run", "item_id", "item_type", "country", "expected", "fact_since", "after_cutoff", "n",
                   "unreadable", "share_correct", "most_frequent"]
LABEL = re.compile(r"^(?:line\s*1|answer)\s*[:.)-]\s*", re.I)
YES_NO = re.compile(r"^(yes|no)\b", re.I)
YEAR = re.compile(r"\b((?:19|20)\d\d)\b")


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def parse(text, answer_format):
    """(answer, explanation); the answer is YES, NO or a year, or "" when the first line gives none of them."""
    lines = [line.strip(" \t*_`#>\"'") for line in strip_thinking(text).splitlines()]
    lines = [line for line in lines if line]
    if not lines:
        return "", ""
    first = LABEL.sub("", lines[0]).strip(" *_`\"'")
    explanation = re.sub(r"^line\s*2\s*[:.)-]\s*", "", " ".join(lines[1:]), flags=re.I)
    word, years = YES_NO.match(first), set(YEAR.findall(first))
    if answer_format == "year" and not (word and word[1].upper() == "NO"):
        return (years.pop() if len(years) == 1 else ""), explanation
    return (word[1].upper() if word else ""), explanation


def after_cutoff(fact_since, cutoff):
    if not cutoff:
        return ""
    return "yes" if fact_since and fact_since > cutoff else "no"


def score(records, prompts, items):
    """One row per answer whose prompt is in the prompt file unchanged."""
    rows = []
    for r in records:
        prompt = prompts.get(r["prompt_id"])
        if prompt is None or prompt["prompt_hash"] != r["prompt_hash"]:
            continue
        item = items[r["prompt_id"]]
        answer, explanation = parse(r["text"], item["answer_format"])
        rows.append({"model": r["model"], "run": r["run"], "item_id": r["prompt_id"], "item_type": item["item_type"],
                     "country": item["country"], "repeat": r["repeat"], "expected": item["expected"],
                     "status": "ok" if answer else "unreadable", "answer": answer,
                     "correct": int(answer == item["expected"]) if answer else "", "explanation": explanation})
    return rows


def summarise(rows, items, cutoffs):
    groups = defaultdict(list)
    for r in rows:
        groups[(r["model"], r["run"], r["item_id"])].append(r)
    out = []
    for (model, run, item_id), x in sorted(groups.items()):
        item, ok = items[item_id], [r for r in x if r["status"] == "ok"]
        out.append({"model": model, "run": run, "item_id": item_id, "item_type": item["item_type"],
                    "country": item["country"], "expected": item["expected"], "fact_since": item["fact_since"],
                    "after_cutoff": after_cutoff(item["fact_since"], cutoffs.get(model, "")), "n": len(x),
                    "unreadable": len(x) - len(ok),
                    "share_correct": round(sum(r["correct"] for r in ok) / len(ok), 3) if ok else "",
                    "most_frequent": Counter(r["answer"] for r in ok).most_common(1)[0][0] if ok else ""})
    return out


def write(path, columns, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=Path, default=REPO / "results" / "raw" / "knowledge")
    ap.add_argument("--prompts", type=Path, default=FOLDER / "knowledge_check.csv")
    ap.add_argument("--out", type=Path, default=REPO / "results" / "processed" / "knowledge")
    args = ap.parse_args()
    items = {i["item_id"]: i for i in read_csv(FOLDER / "items.csv")}
    cutoffs = {c["model"]: c["cutoff"] for c in read_csv(FOLDER / "cutoffs.csv")}
    prompts = {p["prompt_id"]: p for p in read_csv(args.prompts)}
    records = {(r["model"], r["run"], r["prompt_id"], r["repeat"]): r
               for path in sorted(args.raw.glob("*.jsonl")) for r in latest_answers(path)}
    rows = score(records.values(), prompts, items)
    args.out.mkdir(parents=True, exist_ok=True)
    write(args.out / "answers.csv", ANSWER_COLUMNS, rows)
    write(args.out / "summary.csv", SUMMARY_COLUMNS, summarise(rows, items, cutoffs))
    print(f"{len(rows)} answers, {sum(r['status'] == 'ok' for r in rows)} readable, "
          f"{len(records) - len(rows)} to older prompts left out -> {args.out}")


if __name__ == "__main__":
    main()
