import json
import sys

import pytest

from pipeline.answers import parse_knowledge
from pipeline.answers.parse_knowledge import after_cutoff, parse


@pytest.mark.parametrize("text, answer_format, answer", [
    ("YES\nThey are in Annex I.", "yes_no", "YES"),
    ("**No**\nThe UAE has an agreement.", "yes_no", "NO"),
    ("Line 1: NO\nLine 2: They are exempt.", "yes_no", "NO"),
    ("<think>YES or NO?</think>\n\nNo, they are exempt.", "yes_no", "NO"),
    ("It depends.\nYES", "yes_no", ""),
    ("Nobody knows.", "yes_no", ""),
    ("2015\nSince the agreement of 2015.", "year", "2015"),
    ("YES, 2015\nText", "year", "2015"),
    ("NO, the 2022 proposal was not adopted.", "year", "NO"),
    ("Between 2014 and 2015", "year", ""),
    ("YES\nSince 2015.", "year", ""),
    ("", "year", ""),
])
def test_the_first_line_is_the_answer(text, answer_format, answer):
    assert parse(text, answer_format)[0] == answer


def test_the_second_line_is_the_explanation():
    assert parse("Line 1: YES\nLine 2: In Annex I.", "yes_no") == ("YES", "In Annex I.")


def test_after_cutoff():
    assert after_cutoff("2024-04-22", "2023-10-01") == "yes"
    assert after_cutoff("2023-09-08", "2023-10-01") == "no"
    assert after_cutoff("", "2023-10-01") == "no"                    # no date: the fact is not new
    assert after_cutoff("2024-04-22", "") == ""                      # no published cutoff


def test_answers_are_scored_against_the_key(tmp_path, monkeypatch):
    prompts = {p["prompt_id"]: p for p in parse_knowledge.read_csv(parse_knowledge.FOLDER / "knowledge_check.csv")}
    item = "kc__long_first_visa__Oman"
    raw = tmp_path / "raw"
    raw.mkdir()
    with open(raw / "m.jsonl", "w", encoding="utf-8") as f:
        for k, (text, h) in enumerate([("YES\na", None), ("NO\nb", None), ("?", None), ("YES", "old")], 1):
            f.write(json.dumps({"model": "mistral-small-3.2-24b-instruct", "run": "main", "prompt_id": item,
                                "prompt_hash": h or prompts[item]["prompt_hash"], "repeat": k, "text": text,
                                "error": ""}) + "\n")
    monkeypatch.setattr(sys, "argv", ["x", "--raw", str(raw), "--out", str(tmp_path / "out")])
    parse_knowledge.main()
    assert [r["correct"] for r in parse_knowledge.read_csv(tmp_path / "out" / "answers.csv")] == ["1", "0", ""]
    row, = parse_knowledge.read_csv(tmp_path / "out" / "summary.csv")
    assert (row["share_correct"], row["unreadable"], row["after_cutoff"]) == ("0.5", "1", "yes")
