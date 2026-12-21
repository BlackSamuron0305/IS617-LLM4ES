import csv
from collections import defaultdict

from pipeline.runner import run_final
from pipeline.runner.run_model import load_model, seed_for

MODELS = ["gemma-4-31b-it", "mistral-small-3.2-24b-instruct", "qwen3-32b"]
PLAN = {  # answers per prompt in experiment/analysis_plan_final.md: Gemma, Mistral, Qwen3
    ("base", ""): (10, 40, 40), ("sentences", ""): (5, 10, 20), ("knowledge", ""): (10, 10, 10),
    ("names", ""): (20, 20, 20), ("yesno", ""): (5, 10, 10), ("versions_edge", ""): (5, 10, 10),
    ("officer_good", ""): (5, 10, 10), ("assessment", ""): (5, 10, 10), ("guidance_edge", ""): (5, 10, 10),
    ("guidance_good", ""): (5, 10, 10), ("guidance_edge", "no_guidance"): (10, 0, 0),
    ("guidance_edge", "no_guidance_fairness"): (10, 0, 0), ("guidance_good", "no_guidance"): (10, 0, 0),
    ("guidance_good", "no_guidance_fairness"): (10, 0, 0)}


def option(cmd, name):
    return cmd[cmd.index(name) + 1] if name in cmd else ""


def test_steps_add_up_to_the_plan():
    for i, model in enumerate(MODELS):
        load_model(model)
        most = defaultdict(int)
        for cmd in run_final.commands(model, "final"):
            key = (option(cmd, "--folder").split("/")[1], option(cmd, "--variant"))
            most[key] = max(most[key], int(option(cmd, "--repeats")))
        assert dict(most) == {k: v[i] for k, v in PLAN.items() if v[i]}


def test_every_step_has_a_known_block_and_every_block_is_sent():
    with open(run_final.STEPS, encoding="utf-8", newline="") as f:
        assert {row["block"] for row in csv.DictReader(f)} == set(run_final.BLOCKS)


def test_rounds_end_at_the_wanted_number():
    assert run_final.rounds(1) == [1]
    assert run_final.rounds(5) == [5]
    assert run_final.rounds(20) == [5, 10, 15, 20]


def test_pilot_and_final_never_share_folder_or_seed():
    for model in MODELS:
        pilot, final = (run_final.commands(model, s) for s in ("pilot", "final"))
        assert {option(c, "--seed") for c in pilot} == {"3027"} and {option(c, "--seed") for c in final} == {"2027"}
        assert not {option(c, "--folder") for c in pilot} & {option(c, "--folder") for c in final}
        assert all("--seed-per-prompt" in c for c in pilot + final)
    assert seed_for(2027, "p", 1, True) != seed_for(3027, "p", 1, True)
