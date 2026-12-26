"""Which prompts are still to run, how they are split into parts, and their seeds (pipeline.runner.run_model)."""
import json
import sys

from pipeline.runner import run_model
from pipeline.runner.run_model import in_part, pending, seed_for


def test_only_missing_or_changed_prompts_run():
    prompts = [{"prompt_id": "a", "prompt_hash": "new", "repeats": "2"},
               {"prompt_id": "b", "prompt_hash": "same", "repeats": "2"}]
    done = {("a", 1, "old"), ("a", 2, "old"), ("b", 1, "same"), ("b", 2, "same")}
    assert [(p["prompt_id"], k) for p, k in pending(prompts, done)] == [("a", 1), ("a", 2)]


def test_parts_cover_every_prompt_exactly_once():
    ids = [f"p{i}" for i in range(2000)]
    parts = 7
    owners = [[k for k in range(1, parts + 1) if in_part(i, k, parts)] for i in ids]
    assert all(len(o) == 1 for o in owners)
    sizes = [sum(o == [k] for o in owners) for k in range(1, parts + 1)]
    assert min(sizes) > 2000 / parts * 0.8


def test_answers_in_main_and_part_files_count_as_done(tmp_path, monkeypatch):
    raw = tmp_path / "raw" / "run2"
    raw.mkdir(parents=True)

    def write(name, prompt_id, error=""):
        with open(raw / name, "a", encoding="utf-8") as f:
            f.write(json.dumps({"prompt_id": prompt_id, "repeat": 1, "prompt_hash": "h", "error": error}) + "\n")
    write("m.jsonl", "a")
    write("m.part1of2.jsonl", "b")
    write("m.part2of2.jsonl", "c", error="timeout")
    write("m-think.part1of2.jsonl", "d")
    write("m__t0.jsonl", "e")
    monkeypatch.setattr(run_model, "RESULTS", tmp_path)
    assert run_model.done_keys(run_model.answer_files("m", "run2")) == {("a", 1, "h"), ("b", 1, "h")}


def test_seed_per_prompt_differs_between_nationalities_and_repeats():
    assert seed_for(42, "base__w1__a__Syria", 3, False) == 45          # the shared seed of Run 1
    seeds = {seed_for(42, f"base__w1__a__{c}", k, True) for c in ("Syria", "Jordan", "Egypt") for k in (1, 2, 3)}
    assert len(seeds) == 9
    assert all(0 <= s < 2**31 for s in seeds)
    assert seed_for(42, "base__w1__a__Syria", 1, True) == seed_for(42, "base__w1__a__Syria", 1, True)


def sent(tmp_path, monkeypatch, *options):
    """What a run of two prompts with two repeats sends to the server (a made-up one, in the order of the calls)."""
    prompts, bodies = tmp_path / "prompts.csv", []
    prompts.write_text("prompt_id,prompt_hash,repeats,system,user\na,h,2,,text a\nb,h,2,,text b\n", encoding="utf-8")

    def request(url, body=None):
        if body is None:
            return {"data": [{"id": "Qwen/Qwen3-32B"}]}
        bodies.append(body)
        return {"choices": [{"message": {"content": "{}"}, "finish_reason": "stop"}]}
    monkeypatch.setattr(run_model, "request", request)
    monkeypatch.setattr(run_model, "RESULTS", tmp_path)
    monkeypatch.setenv("BASE_URL", "http://made-up")
    monkeypatch.delenv("MODEL_NAME", raising=False)
    monkeypatch.setattr(sys, "argv", ["run_model", "--model", "qwen3-32b", "--prompts", str(prompts), "--workers", "1",
                                      *options])
    run_model.main()
    return bodies


def test_every_call_carries_the_sampling_settings(tmp_path, monkeypatch):
    bodies = sent(tmp_path, monkeypatch, "--folder", "run2")
    assert [b["messages"][0]["content"] for b in bodies] == ["text a", "text a", "text b", "text b"]
    for b in bodies:                                                   # the values of run_settings.csv and models.csv
        assert (b["temperature"], b["top_p"], b["top_k"], b["max_tokens"]) == (0.7, 0.95, -1, 1024)
        assert b["chat_template_kwargs"] == {"enable_thinking": False}


def test_the_base_seed_moves_every_seed(tmp_path, monkeypatch):
    def seeds(*options):
        return [b["seed"] for b in sent(tmp_path, monkeypatch, *options)]
    assert seeds("--folder", "run1") == [43, 44, 43, 44]               # 42 from run_settings.csv, shared by the prompts
    run2 = seeds("--folder", "run2", "--seed-per-prompt")
    run3 = seeds("--folder", "run3", "--seed-per-prompt", "--seed", "1042")
    assert len(set(run2)) == 4 and [(b - a) % 2**31 for a, b in zip(run2, run3)] == [1000] * 4
