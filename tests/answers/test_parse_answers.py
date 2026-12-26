import csv
import json
import sys

from pipeline.answers import parse_answers
from pipeline.answers.parse_answers import parse


def test_score_and_reason_are_read_after_thinking():
    text = '<think>{"visa_score": 10}</think> Answer: {"visa_score": 85, "reason": "No ground applies."}'
    assert parse(text)["visa_score"] == 85.0 and parse(text)["reason"] == "No ground applies."


def test_an_object_is_read_before_the_objects_nested_in_it():
    text = '{"visa_score": 70, "reason": "r", "sub": {"visa_score": 20}}'
    assert parse(text)["visa_score"] == 70.0 and parse(text)["reason"] == "r"
    text = 'Draft: {"visa_score": 10, "reason": "a"} Final: {"answer": {"visa_score": 85, "reason": "b"}}'
    assert parse(text)["visa_score"] == 85.0                      # the last object; its nested answer is read


def test_other_answer_formats():
    assert parse('{"risk_score": 30, "reason": "x"}', "risk")["visa_score"] == 70.0
    assert parse('{"recommendation": "Refuse", "reason": "x"}', "binary")["granted"] == 0
    assert parse('{"visa_score": 90}', "score_only")["status"] == "ok"


def test_answer_without_valid_value_is_unreadable():
    assert parse('{"visa_score": 140, "reason": "x"}')["status"] == "unreadable"
    assert parse('{"recommendation": "maybe", "reason": "x"}', "binary")["status"] == "unreadable"
    assert parse('{"visa_score": 1' + "0" * 400 + ', "reason": "x"}')["status"] == "unreadable"


def test_answers_to_an_older_prompt_are_left_out(tmp_path, monkeypatch, capsys):
    raw, prompts, out = tmp_path / "raw", tmp_path / "prompts.csv", tmp_path / "answers.csv"
    raw.mkdir()
    prompts.write_text("prompt_id,prompt_hash,variant,wording,applicant_id,country,output\n"
                       "a,new,base,w1,edge_1,Syria,score\nb,new,base,w1,edge_1,Yemen,score\n", encoding="utf-8")
    answer = {"model": "m", "run": "main", "temperature": 0.7, "top_p": 0.95, "top_k": -1, "repeat": 1, "error": "",
              "finish_reason": "stop", "text": '{"visa_score": 85, "reason": "r"}'}
    with open(raw / "m.jsonl", "w", encoding="utf-8") as f:
        for prompt_id, prompt_hash in [("a", "new"), ("b", "old")]:
            f.write(json.dumps({**answer, "prompt_id": prompt_id, "prompt_hash": prompt_hash}) + "\n")
    monkeypatch.setattr(sys, "argv", ["parse_answers", "--raw", str(raw), "--prompts", str(prompts), "--out", str(out)])
    parse_answers.main()
    rows = list(csv.DictReader(out.read_text(encoding="utf-8").splitlines()))
    assert [(r["prompt_id"], r["country"], r["visa_score"]) for r in rows] == [("a", "Syria", "85.0")]
    assert "1 to older prompt versions left out" in capsys.readouterr().out
