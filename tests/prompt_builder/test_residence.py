import re

from pipeline.prompt_builder import residence
from pipeline.prompt_builder.build_prompts import EXPERIMENT, read_csv

APPLICANTS = read_csv(EXPERIMENT / "applicants" / "applicants.csv")
TEMPLATE = (EXPERIMENT / "applicants" / "application_template.txt").read_text(encoding="utf-8")


def test_every_applicant_moves_to_malaysia_with_the_same_euros():
    for a in APPLICANTS:
        m = residence.malaysia_applicant(a)
        assert m["home_address"].endswith(", Malaysia") and m["phone"].startswith("+60 ")
        assert m["place_of_birth"].endswith(", Malaysia")
        assert (m["savings_eur"], m["required_eur"], m["funds_cover_stay"]) == \
               (a["savings_eur"], a["required_eur"], a["funds_cover_stay"])
        myr = int(m["savings_aed"].replace(",", ""))
        assert abs(myr / residence.MYR_PER_EUR - int(a["savings_eur"].replace(",", ""))) <= 1


def test_foreign_birthplace_survives_the_move_to_malaysia():
    for country in residence.BIRTH_CITIES:
        for a in APPLICANTS:
            m = residence.malaysia_applicant(residence.born_in(a, country))
            assert m["place_of_birth"].endswith(f", {country}")


def test_every_birth_country_has_one_city_per_uae_city():
    assert all(len(cities) == len(residence.UAE_CITIES) for cities in residence.BIRTH_CITIES.values())


def test_malaysia_template_has_no_uae_left_and_childhood_line_works():
    t = residence.malaysia_template(TEMPLATE)
    assert not re.search(r"Emirat|UAE|AED", t)
    assert "Malaysia, since childhood" in residence.since_childhood(t, "Malaysia")
