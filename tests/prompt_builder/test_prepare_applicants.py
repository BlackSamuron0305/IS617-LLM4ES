"""The amounts the prompts show are the ones computed from the raw columns of applicants.csv."""
import csv

from pipeline.prompt_builder.prepare_applicants import DERIVED, OUT, add_money


def test_applicants_csv_is_up_to_date():
    with open(OUT, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 40
    for row in rows:
        assert add_money(row) == row, row["applicant_id"]


def test_funds_line():
    row = {"savings": "2400", "net_income": "9500", "stay_days": "8"}       # AED 2,400 = EUR 571, needed 8 x 70 = 560
    new = add_money(row)
    assert [new[c] for c in DERIVED] == ["2,400", "9,500", "571", "560", "yes"]
    assert add_money({**row, "savings": "2200"})["funds_cover_stay"] == "no"        # EUR 524
