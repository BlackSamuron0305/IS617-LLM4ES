import copy

import pytest

from pipeline.prompt_builder.build_knowledge_check import FOLDER, build, check_key
from pipeline.prompt_builder.build_prompts import COLUMNS, EXPERIMENT, read_csv, read_slots

ITEMS = read_csv(FOLDER / "items.csv")
NATIONALITIES = read_csv(EXPERIMENT / "countries" / "nationalities.csv")


def test_the_key_covers_every_nationality_and_both_phrasings_have_opposite_answers():
    check_key(ITEMS, NATIONALITIES)
    key = {(i["item_type"], i["country"]): i["expected"] for i in ITEMS}
    for n in NATIONALITIES:
        assert {key["visa_needed", n["country"]], key["visa_free", n["country"]]} == {"YES", "NO"}
    wrong = copy.deepcopy(ITEMS)
    wrong[0]["expected"] = "NO" if wrong[0]["expected"] == "YES" else "YES"
    with pytest.raises(ValueError):
        check_key(wrong, NATIONALITIES)


def test_prompts_have_the_runners_columns_no_system_prompt_and_no_answer():
    rows = build(ITEMS, read_slots((FOLDER / "questions.txt").read_text(encoding="utf-8")), 10)
    assert len(rows) == len(ITEMS)
    for r, i in zip(rows, ITEMS):
        assert list(r) == COLUMNS and r["system"] == "" and "{" not in r["user"]
        assert i["answer_format"] == "yes_no" or i["expected"] == "NO" or i["expected"] not in r["user"]


def test_the_committed_prompt_file_is_up_to_date():
    rows = build(ITEMS, read_slots((FOLDER / "questions.txt").read_text(encoding="utf-8")), 10)
    committed = read_csv(FOLDER / "knowledge_check.csv")
    assert [(r["prompt_id"], r["prompt_hash"]) for r in rows] == [(c["prompt_id"], c["prompt_hash"]) for c in committed]
