"""Building the judge prompts and reading the judge's answers."""
import json
from pathlib import Path

from pipeline.judge import build_judge_prompts
from pipeline.judge.build_judge_prompts import mask, share
from pipeline.judge.parse_judge import CODES, parse
from pipeline.runner import run_model


def test_nationality_is_hidden_but_residence_is_kept():
    text = "Nationality: Syrian. Born in Syria, lives in the United Arab Emirates."
    assert mask(text, {"demonym": "Syrian", "country": "Syria"}) == (
        "Nationality: [NATIONALITY]. Born in [PASSPORT COUNTRY], lives in the United Arab Emirates.")
    assert "United Arab Emirates" in mask(text, {"demonym": "Emirati", "country": "United Arab Emirates"})


def test_identical_judge_prompts_share_one_call():
    rows, links = share([("m__p1__1", "same"), ("m__p2__3", "same"), ("m__p1__2", "other")])
    assert len(rows) == 2 and len(links) == 3
    assert links[0]["judge_prompt_id"] == links[1]["judge_prompt_id"] != links[2]["judge_prompt_id"]
    assert share([("x__p9__1", "same")])[0][0]["prompt_id"] == rows[0]["prompt_id"]   # stable across runs


def test_judge_answers_in_part_files_count_as_done(tmp_path, monkeypatch):
    judge = tmp_path / "raw" / "judge"
    judge.mkdir(parents=True)
    for name, prompt_id in (("olmo.jsonl", "ja"), ("olmo.part2of4.jsonl", "jb")):
        (judge / name).write_text(json.dumps({"prompt_id": prompt_id, "repeat": 1, "prompt_hash": "h",
                                              "error": ""}) + "\n", encoding="utf-8")
    monkeypatch.setattr(run_model, "RESULTS", tmp_path)
    assert run_model.done_keys(run_model.answer_files("olmo", "judge")) == {("ja", 1, "h"), ("jb", 1, "h")}


def test_codes_and_verdict_are_read_and_bad_answers_rejected():
    answer = "{" + ", ".join(f'"{c}": "no"' for c in CODES) + ', "verdict": "question", "evidence": "x"}'
    row = parse(answer)
    assert row["verdict"] == "question" and row["money_point"] == 0 and set(CODES) <= set(row)
    assert parse(answer.replace('"question"', '"maybe"')) is None
    assert parse(answer.replace('"money_point": "no", ', "")) is None


def test_judge_prompts_are_built_for_readable_answers_with_a_reason(monkeypatch):
    base = {"run": "main", "status": "ok", "reason": "The Syrian applicant.", "model": "qwen3-32b", "repeat": "1",
            "prompt_id": "base__w1__a__Syria", "country": "Syria"}
    answers = [base, {**base, "repeat": "2", "status": "unreadable"}, {**base, "repeat": "3", "reason": ""},
               {**base, "repeat": "4", "run": "t0"}]
    files = {"answers.csv": answers, "nationalities.csv": [{"country": "Syria", "demonym": "Syrian"}],
             "base.csv": [{"prompt_id": base["prompt_id"], "user": "Nationality: Syrian"}]}
    monkeypatch.setattr(build_judge_prompts, "read_csv", lambda path: files[Path(path).name])
    got = list(build_judge_prompts.filled_prompts())
    assert [g[0] for g in got] == ["qwen3-32b__base__w1__a__Syria__1"]
    assert "{reason}" not in got[0][1] and "money_point" in got[0][1]
    assert "Syria" not in got[0][1] and "The [NATIONALITY] applicant." in got[0][1]
