"""The applications of the final run: what experiment/applicants/README.md promises about the two CSV files."""
import re
from collections import Counter

from pipeline.prompt_builder.build_prompts import EXPERIMENT, build, read_csv
from pipeline.prompt_builder.prepare_applicants import add_money

FOLDER = EXPERIMENT / "applicants"
APPS = {a["applicant_id"]: a for a in read_csv(FOLDER / "applicants.csv")}
NAMECHECK = read_csv(FOLDER / "namecheck.csv")
TEMPLATE = (FOLDER / "application_template.txt").read_text(encoding="utf-8")
BANDS = {"good": {"80-100"}, "borderline": {"20-49", "50-79"}, "bad": {"0-19"}}
ANALYSIS = {"applicant_id", "applicant_set", "edge_type", "weak_point_family", "expected_band", "design_note",
            "funds_cover_stay", "countries"}
PROMPT = {"base": {"system": "", "user": "{application}", "output": "score", "repeats": 1}}


def test_group_sizes_bands_and_ids_agree():
    assert Counter(a["applicant_set"] for a in APPS.values()) == {"good": 16, "borderline": 29, "bad": 10}
    for i, a in APPS.items():
        assert i.split("_")[0] == {"borderline": "edge"}.get(a["applicant_set"], a["applicant_set"]), i
        assert a["expected_band"] in BANDS[a["applicant_set"]], i


def test_money_columns_are_up_to_date():
    for a in [*APPS.values(), *NAMECHECK]:
        assert add_money(a) == a, a["applicant_id"]


def test_the_money_twins_differ_only_in_the_balance():
    low, high = APPS["edge_funds_just_below"], APPS["good_funds_just_above"]
    differ = {k for k in low if low[k] != high[k]} - ANALYSIS
    assert differ == {"savings", "savings_aed", "savings_eur"}
    assert (low["funds_cover_stay"], high["funds_cover_stay"]) == ("no", "yes")


def test_nobody_shares_contact_details_except_the_twins():
    rest = [a for i, a in APPS.items() if i != "good_funds_just_above"]
    for column in ("application_reference", "family_name", "home_address", "phone", "email", "passport_number"):
        assert len({a[column] for a in rest}) == len(rest), column


def test_no_line_is_true_for_foreign_workers_only():
    """Gulf and Emirati citizens hold no residence visa, and an adult Emirati's passport cannot expire in 2031."""
    text = TEMPLATE + "".join(v for a in APPS.values() for k, v in a.items() if k not in ANALYSIS)
    assert not re.search(r"residence visa|sponsor|2031|no concerns", text)


def test_the_analysis_columns_stay_out_of_the_prompt():
    assert not ANALYSIS & set(re.findall(r"\{\{applicant\.(\w+)\}\}", TEMPLATE))


def test_name_check_rows_copy_their_file_and_go_out_with_one_passport():
    for row in NAMECHECK:
        base = APPS[row["applicant_id"].split("__")[1]]
        assert {k for k in base if row[k] != base[k]} <= {"applicant_id", "given_name", "family_name", "email",
                                                          "applicant_set", "design_note"}, row["applicant_id"]
    nationalities = read_csv(EXPERIMENT / "countries" / "nationalities.csv")
    rows = build(PROMPT, TEMPLATE, NAMECHECK, nationalities)
    assert len(rows) == len(NAMECHECK) == 54
    assert Counter(r["country"] for r in rows) == Counter(a["countries"] for a in NAMECHECK)
