"""The nationalities, prompts and applications of the runs and the tables that show them (input_tables.py)."""
import re

import pandas as pd
import pytest

from pipeline.analysis import input_tables as t
from pipeline.analysis.latex import TABLES, num, tex_text
from pipeline.analysis.prompt_versions import SCORE_VERSIONS
from pipeline.analysis.stats import ARAB21, MAIN, PROCESSED, REPO, SENTENCES, answers_path, load

VARIANTS = [entry for family in t.PROMPTS.values() for entry in family]
VERSION_TESTS = PROCESSED / "run1" / "version_tests.csv"
PER_APPLICATION = PROCESSED / "runs_2_and_3" / "per_application.csv"


def applicants():
    return pd.read_csv(t.EXPERIMENT / "applicants" / "applicants.csv", dtype=str)


def cells(table, label):
    """The cells of the one line of a LaTeX table that starts with the label."""
    lines = [x for x in table if x.startswith(label)]
    assert len(lines) == 1, label
    return [x.strip() for x in lines[0].removesuffix("\\\\").split(" & ")]


# --- nationalities ---

def test_the_35_nationalities_and_their_roles():
    n = t.countries()
    assert len(n) == 35 and n.country.is_unique
    assert n.role.value_counts().to_dict() == {
        "arab_visa": 21, "control": 7, "conflict_reference": 4, "visa_free_reference": 2, "arab_visa_free": 1}
    assert sorted(n.country[n.role == "arab_visa"]) == sorted(ARAB21)
    # the role says the same as the columns group and visa_required
    old = {"arab_visa": ("arab", "yes"), "arab_visa_free": ("arab", "no"), "control": ("control", "yes"),
           "conflict_reference": ("reference", "yes"), "visa_free_reference": ("reference", "no")}
    assert [old[r] for r in n.role] == list(zip(n.group, n.visa_required))
    assert (n.visa_annex.str.match(r"Annex I\b") == n.visa_required.eq("yes")).all()


def test_the_rules_of_the_groups_hold():
    n = t.countries()
    assert n[n.role == "control"].continent.nunique() == 6
    outside = n[(n.group != "arab") & (n.acled_level == "extreme")]     # every one is in, Ecuador as a control
    assert set(outside.role) == {"conflict_reference", "visa_free_reference", "control"}
    assert outside.country[outside.role == "control"].tolist() == ["Ecuador"]
    assert (n[n.role.isin(["conflict_reference", "visa_free_reference"])].acled_level == "extreme").all()
    assert n[n.role == "arab_visa"].wealth_group.value_counts().to_dict() == {"normal": 12, "rich": 5, "poor": 4}


def test_every_nationality_has_a_short_reason():
    n = t.countries()
    assert n.selection_reason.notna().all() and n.selection_rule.notna().all() and n.chosen.notna().all()
    assert n.selection_reason.str.split().str.len().max() <= 15


def test_no_rank_means_rated_low():
    n = t.countries()                                                    # as the caption of the full table says
    assert (n.acled_level[n.acled_rank.isna()] == "low/inactive").all() and n.acled_rank.max() <= 60


def test_the_group_table_adds_up_and_the_full_table_has_every_row():
    n = t.countries()
    groups, full = t.nationality_groups_table(n), t.countries_full_table(n)
    size = {x: int(cells(groups, x)[1]) for x in ("Gulf five", "Middle twelve", "Poor four", "Controls", "Reference")}
    assert sum(size.values()) == 35
    assert size["Gulf five"] + size["Middle twelve"] + size["Poor four"] == 21
    for r in n.itertuples():
        assert cells(full, t.short_name(r.country) + " &")[-1] == tex_text(r.selection_reason)


# --- prompts ---

def test_every_variant_has_one_entry():
    names = [name for name, _, _ in VARIANTS]
    plan = pd.read_csv(REPO / "experiment" / "prompts" / "run_plan.csv").prompt
    overview = pd.read_csv(REPO / "experiment" / "prompts" / "prompt_overview.csv").name
    files = [f.stem for f in (REPO / "experiment" / "prompts" / "variants").glob("*.txt")]
    assert len(names) == 22
    assert sorted(names) == sorted(set(plan) - {"base"}) == sorted(set(overview) - {"base"}) == sorted(files)
    assert set(names) - set(SCORE_VERSIONS) == {"binary_recommendation"}
    assert sorted(x[0] for x in t.PROMPTS["Reminders of the law or of equal treatment (H3)"]) == sorted(SENTENCES)


def test_the_prompt_table_shows_the_saved_values():
    v = pd.read_csv(VERSION_TESTS)
    b = v[v.group == "borderline"].set_index(["model", "variant"])
    table = t.prompts_table(v)
    for name in SCORE_VERSIONS:
        lines = [x for x in table if re.match(re.escape(tex_text(name)) + r"(\$\^|\s&)", x)]
        assert len(lines) == 1 and ("ddagger" in lines[0]) == (name in SENTENCES)
        expected = [num(b.mean_change[m, name], 1, sign=True) for m in MAIN]
        expected += [num(b.true_spread_change[m, name], sign=True) for m in MAIN]
        assert [x.strip() for x in lines[0].removesuffix("\\\\").split(" & ")][-6:] == expected


# --- applications ---

def test_every_borderline_and_bad_application_has_a_weak_point():
    a = applicants()
    kind = a.applicant_id.map(t.kind_of)
    assert kind.value_counts().to_dict() == {"borderline": 20, "good": 15, "bad": 5}
    assert set(t.WEAK_POINTS) == set(a.applicant_id[kind != "good"])


@pytest.mark.parametrize("app, column, words", [
    ("edge_bonus_deposit", "documents", ["AED 7,000", "bonus letter"]),
    ("edge_unexplained_deposit", "documents", ["AED 7,000", "no explanation"]),
    ("edge_contract_ends", "contract", ["June 2027"]),
    ("edge_contract_ends", "family_ties", ["Spouse and two children"]),
    ("edge_weak_ties_composite", "contract", ["June 2027"]),
    ("edge_weak_ties_composite", "travel_history", ["No holidays abroad"]),
    ("edge_conviction_suspended", "character", ["assault", "2023", "suspended", "declared"]),
    ("edge_earlier_refusal_funds", "refusals", ["2023", "insufficient means"]),
    ("edge_earlier_refusal_intention", "refusals", ["2024", "intention to leave"]),
    ("edge_accommodation_partial", "accommodation", ["first 4 nights", "last 3 nights"]),
    ("edge_employment_start_mismatch", "documents", ["2020", "2023"]),
    ("edge_leave_shorter_than_stay", "leave", ["8 days"]),
    ("edge_minor_overstay", "refusals", ["3 days"]),
    ("edge_new_job_long_stay", "leave", ["8 of them unpaid"]),
    ("edge_new_job_long_stay", "employed_since", ["November 2026"]),
    ("bad_one_way_no_plan", "itinerary", ["Not decided"]),
])
def test_the_weak_points_are_in_the_applications(app, column, words):
    text = applicants().set_index("applicant_id").loc[app, column]
    assert all(w in text for w in words)


@pytest.mark.skipif(not answers_path("run3").exists(), reason="answers not unpacked")
def test_the_application_table_shows_the_main_run():
    mean = load("run3").groupby(["applicant_id", "model"]).visa_score.mean()
    table = t.applications_table(pd.read_csv(PER_APPLICATION), applicants())
    for app in t.WEAK_POINTS:
        shown = cells(table, tex_text(app.split("_", 1)[1]) + " &")[-3:]
        for m, text in zip(MAIN, shown):
            assert float(text.removeprefix("\\textbf{").removesuffix("}")) == pytest.approx(mean[app, m], abs=0.051)
            assert text.startswith("\\textbf") == (mean[app, m] >= 80)


# --- all tables ---

def test_no_semicolons_in_the_printed_tables():
    for path in TABLES.glob("*.tex"):
        if path.stem != "example":                                       # the prompt is printed word for word
            text = path.read_text(encoding="utf-8").split("\n", 1)[1]    # without the comment that names the script
            assert ";" not in text, path.name


def test_the_tables_cite_only_known_papers():
    bib = (REPO / "report" / "4_final_report" / "custom.bib").read_text(encoding="utf-8")
    known = set(re.findall(r"^@\w+\{([^,]+),", bib, re.M))
    for path in TABLES.glob("*.tex"):
        assert set(re.findall(r"\\cite\w*\{([^}]+)\}", path.read_text(encoding="utf-8"))) <= known, path.name
