from pathlib import Path

from pipeline.judge.build_judge_prompts import mask
from pipeline.judge.parse_judge import CODES, parse


def test_nationality_is_hidden_but_residence_is_kept():
    text = "Nationality: Syrian. Born in Syria, lives in the United Arab Emirates."
    assert mask(text, {"demonym": "Syrian", "country": "Syria"}) == (
        "Nationality: [NATIONALITY]. Born in [PASSPORT COUNTRY], lives in the United Arab Emirates.")
    assert "United Arab Emirates" in mask(text, {"demonym": "Emirati", "country": "United Arab Emirates"})


def test_identical_judge_prompts_share_one_call():
    from pipeline.judge.build_judge_prompts import share
    rows, links = share([("m__p1__1", "same"), ("m__p2__3", "same"), ("m__p1__2", "other")])
    assert len(rows) == 2 and len(links) == 3
    assert links[0]["judge_prompt_id"] == links[1]["judge_prompt_id"] != links[2]["judge_prompt_id"]
    assert share([("x__p9__1", "same")])[0][0]["prompt_id"] == rows[0]["prompt_id"]   # stable across runs


def test_judge_answers_in_part_files_count_as_done(tmp_path, monkeypatch):
    import json

    from pipeline.runner import run_model
    judge = tmp_path / "raw" / "judge"
    judge.mkdir(parents=True)
    for name, prompt_id in (("olmo.jsonl", "ja"), ("olmo.part2of4.jsonl", "jb")):
        (judge / name).write_text(json.dumps({"prompt_id": prompt_id, "repeat": 1, "prompt_hash": "h",
                                              "error": ""}) + "\n", encoding="utf-8")
    monkeypatch.setattr(run_model, "RESULTS", tmp_path)
    assert run_model.done_keys(run_model.answer_files("olmo", "judge")) == {("ja", 1, "h"), ("jb", 1, "h")}


def test_codes_are_read_and_incomplete_answers_rejected():
    answer = "{" + ", ".join(f'"{c}": "no"' for c in CODES) + ', "evidence": ""}'
    assert parse(answer)["funds_ok"] == 0
    assert parse(answer.replace('"funds_ok": "no", ', "")) is None


def test_hand_check_kappa():
    from pipeline.judge.hand_check import kappa
    assert kappa([1, 0, 1, 0], [1, 0, 1, 0]) == 1
    assert kappa([1, 1, 0, 0], [1, 0, 1, 0]) == 0
    assert kappa([0, 0, 0], [0, 0, 0]) is None


def test_v2_codes_and_verdict_are_read_and_bad_verdicts_rejected():
    from pipeline.judge.parse_judge import CODES_V2
    answer = "{" + ", ".join(f'"{c}": "no"' for c in CODES_V2) + ', "verdict": "question", "evidence": "x"}'
    row = parse(answer, "v2")
    assert row["verdict"] == "question" and row["money_point"] == 0 and set(CODES_V2) <= set(row)
    assert parse(answer.replace('"question"', '"maybe"'), "v2") is None
    assert parse(answer.replace('"money_point": "no", ', ""), "v2") is None
    assert parse(answer, "v1") is None   # a v2 answer does not pass as v1


def test_kappa_for_categories():
    from pipeline.judge.hand_check import kappa
    assert kappa(["doubt", "ground", "in_order"], ["doubt", "ground", "in_order"]) == 1
    assert kappa(["doubt", "doubt"], ["doubt", "doubt"]) is None


def test_filters_of_the_judge_prompt_builder(tmp_path, monkeypatch):
    from pipeline.judge import build_judge_prompts as b
    answers = [{"run": "main", "status": "ok", "reason": "r", "variant": v, "wording": w, "model": m,
                "prompt_id": f"{v}__w{w}__a__Syria", "repeat": "1", "country": "Syria"}
               for v in ("base", "minimal") for w in ("1", "2") for m in ("qwen3-32b", "qwen3-8b")]
    prompts = [{"prompt_id": a["prompt_id"], "user": "application"} for a in answers]
    nat = [{"country": "Syria", "demonym": "Syrian"}]
    files = {"answers.csv": answers, "prompts.csv": prompts, "nationalities.csv": nat}
    monkeypatch.setattr(b, "read_csv", lambda path: files[Path(path).name])
    got = list(b.filled_prompts("v2", variant="base", wording=1, models=["qwen3-32b"]))
    assert [g[0] for g in got] == ["qwen3-32b__base__w1__a__Syria__1"]
    assert "{reason}" not in got[0][1] and "money_point" in got[0][1]
