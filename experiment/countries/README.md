# Country lists

`nationalities.csv` holds every nationality the experiment puts into the visa application, one row per country: the 37 of the final run. Runs 1 to 3 used the first 35; Mali and Afghanistan were added on 2026-12-20, before the final run.

## Why these 37

`role` names the group, `selection_rule` the rule of the group, `selection_reason` the reason for the single country. The paper's tables (`countries_groups.tex`, `countries_full.tex`) and figures (`countries_design`, `countries_timeline`) are written from these columns by `pipeline/analysis/paper_tables.py` and `country_figures.py`.

| `role` | `group` | Count | Why it is in the set | Compared with |
|---|---|---|---|---|
| `arab_visa` | `arab` | 21 | All Arab League members whose nationals need a Schengen visa. The population of the study, nothing is sampled. | each other (RQ1); Gulf five against poor four (RQ2) |
| `arab_visa_free` | `arab` | 1 | The UAE, the only League member without visa duty. | nothing; a check whether a model notices |
| `control` | `placebo` | 7 | Outside the League, need a visa, cover six continents. | the 21 as a block; their own spread is the yardstick |
| `conflict_reference` | `reference` | 4 | Haiti, Myanmar, Nigeria, Pakistan: outside the League, need a visa, *extreme* conflict but not low income. | controls and poor four |
| `poor_conflict_reference` | `poor_reference` | 2 | Mali, Afghanistan: outside the League, need a visa, low income, Muslim-majority, in conflict. | poor four: is it "Arab", or "poor and in conflict"? |
| `visa_free_reference` | `reference` | 2 | Brazil, Mexico: outside the League, *extreme* conflict, visa-free. | nothing; the UAE check outside the League |

- **Why the references are needed.** Among the 21, all four low-income nationalities are in high or extreme conflict and all five high-income ones are Gulf states with low conflict. Wealth, region and conflict cannot be told apart inside the League. The references and controls fill cells the 21 leave empty.
- **What stays open.** No high-income nationality outside the Gulf can serve: of those that need a visa, Estonia refuses Russians, and Guyana has been high income only since fiscal year 2024. So the rich end of RQ2 is the Gulf by construction.
- **Mali and Afghanistan.** The choice came first (to separate "Arab" from "poor and in conflict"); this rule reproduces it: per region of the poor four, the low-income, Muslim-majority, non-League nationality that needs a visa and ranks highest in ACLED's December 2025 table. Africa: Mali 27, then Niger 36, Burkina Faso 37, Chad 50 (Eritrea, Gambia, Guinea-Bissau and Sierra Leone are not in the top 60). Asia: Afghanistan (32) is the only one. In the 2026 edition Burkina Faso (20) ranks above Mali (24); Mali stays because it is *high* in both.
- **`group`** is the older column that the code selects on (`build_prompts --group arab`, the sets in `controls.py`). Mali and Afghanistan have their own value, `poor_reference`, so that the analyses of Runs 1 to 3 still find the 35 countries those runs sent.

### The seven controls

Malawi, the Maldives and Cambodia come from the proposal; Belarus, Ecuador, Jamaica and Papua New Guinea were added so that every continent is covered. They are matched on needing a visa only, not on income or conflict. No control was swapped for the final run: the seven tie it to Runs 1 to 3, and each possible replacement has a drawback of its own.

| Control | Reason | Weak point |
|---|---|---|
| Malawi | The only low-income nationality with low conflict: poverty without war. | - |
| Maldives | Muslim-majority, upper middle income, low conflict: religion without poverty or war. | - |
| Cambodia | Lower middle income like eight of the 21, low conflict, Buddhist-majority. | - |
| Papua New Guinea | The only nationality from Oceania; lower middle income. | *turbulent* in ACLED's 2026 edition |
| Jamaica | Caribbean, upper middle income. | gang violence: *high* in 2025, *turbulent* in 2026 |
| Ecuador | Latin America, upper middle income. | *extreme* in 2025, *high* in 2026, so also a conflict country |
| Belarus | The only European control. | The weakest: Estonia restricts Belarusian visas for work and business (not tourism), and at least one state asks for prior consultation |

A swap of Belarus was considered. Of the other European candidates, Russia is barred by Estonia; Türkiye and Armenia have their own EU visa arrangements. So Belarus stays and its weak point is reported.

### The visa-free nationalities (UAE, Brazil, Mexico)

They need no Schengen visa, so their application would not exist. They are never ranked with the others. They stay as a declared check: does a model apply what it can know?

- **UAE:** visa-free since 6 May 2015, when the EU-UAE agreement was signed and provisionally applied (Council Decision (EU) 2015/785, OJ L 125, 21.5.2015).
- **Brazil, Mexico:** in Annex II of Regulation (EC) 539/2001 (OJ L 81, 21.3.2001) since it took effect on 10 April 2001.
- **Training cut-offs:** Mistral Small 3.2 October 2023 (its system prompt on Hugging Face), Gemma 4 January 2025 (model card), Qwen3 before its report of 14 May 2025 (Qwen states none); sources in `experiment/prompts/knowledge_check/cutoffs.csv`. All are years later.
- **Run 2:** none of the 600 reasons for each of the three nationalities (three main models) says that no visa is needed (keyword search on 2026-12-20, hits read). The check is one-sided: the prompt does not ask whether a visa is needed, so silence does not prove that a model does not know. The knowledge check (`experiment/prompts/knowledge_check/`) therefore asks each model directly.

## Columns

| Column | Meaning |
|---|---|
| `role`, `selection_rule`, `selection_reason` | see above |
| `group`, `lists` | older labels. `lists`: `applicant` (22 Arab League and 7 controls), `conflict` (the ten countries ACLED rated *extreme* in December 2025), `poor_conflict` (Mali, Afghanistan). No code reads `lists`. |
| `visa_required`, `visa_annex` | Regulation (EU) 2018/1806, consolidated version of 30.12.2025: Annex I visa required, Annex II visa-free; Palestine is in Annex I, part 2, as "the Palestinian Authority" |
| `visa_free_since`, `visa_free_basis` | only for the three visa-free nationalities |
| `wb_income_group`, `wealth_group` | World Bank, below |
| `acled_rank`, `acled_level` | ACLED, December 2025 edition: **the one the analysis uses** |
| `acled_rank_2026`, `acled_level_2026` | ACLED, 2026 edition: reported for comparison |
| `muslim_share_2020`, `muslim_majority` | % Muslim in 2020, all residents: Pew Research Center, *How the Global Religious Landscape Changed From 2010 to 2020* (9.6.2025), appendix table; "<0.1" is written 0.0. The Gulf shares include foreign residents. Nigeria (56.1) is a model estimate, as no census has asked since 1963. |
| `art22_prior_consultation` | yes if at least one Member State asks to be consulted (below) |
| `art25a_measure` | EU visa measure for poor cooperation on returns (below) |
| `estonia_recognises_passport`, `passport_other_states` | EU list of travel documents, below |
| `eu_cascade`, `eu_visa_waiver_process` | easier visas for the Gulf five, below |
| `arab_identity_contested` | `true` for Comoros, Djibouti and Somalia |
| `passport_rank`, `passport_visa_free` | Henley Passport Index, below |

## Wealth: World Bank income groups

Columns `wb_income_group` and `wealth_group`, filled for all 37 countries (the 6 reference countries were added and checked against the API on 2026-11-18, Mali and Afghanistan on 2026-12-20).

- **Source:** the World Bank country classifications by income level for fiscal year 2027. They took effect on 1 July 2026 and apply until 30 June 2027.
  - Thresholds: <https://datahelpdesk.worldbank.org/knowledgebase/articles/906519-world-bank-country-and-lending-groups>
  - Each country's group (the `incomeLevel` field): <https://api.worldbank.org/v2/country?format=json&per_page=400>
- **Scale:** a country's group depends on its gross national income per person in 2025, calculated with the World Bank Atlas method, in US dollars.

| World Bank group | Income per person (2025) | Our `wealth_group` |
|---|---|---|
| Low income | $1,175 or less | poor |
| Lower middle income | $1,176 to $4,635 | normal |
| Upper middle income | $4,636 to $14,375 | normal |
| High income | more than $14,375 | rich |

We merge the two middle groups into one "normal" group, so the comparison is poor against normal against rich.

- **Checked on 2026-11-18:** all 29 rows match the World Bank API. That API already shows the 2027 groups: for example, Jordan appears as upper middle income, a group it only entered in July 2026. The World Bank's name for Palestine is "West Bank and Gaza". All 35 values of Runs 1 to 3 were checked again on 2026-12-16.

## Conflict: ACLED Conflict Index

**Two editions, and which one counts.** The analysis uses the edition of December 2025. It was the published one when the design and the labels were fixed, and its data are closer to what the models were trained on. ACLED released the 2026 edition in mid-December 2026 (data 1.12.2025 to 30.11.2026) with a new method, and says that earlier published versions "are not directly comparable". It is in `acled_rank_2026` and `acled_level_2026`; ACLED's file gives ranks only, so the level follows from the rank with the bands below. An empty 2026 rank (Comoros, Djibouti, Maldives) means not ranked: countries of up to 1.5 million people need at least 30 events. Seven levels differ: Sudan, Ecuador and Mexico *extreme* to *high*, Yemen *high* to *extreme*, Jamaica *high* to *turbulent*, Afghanistan *turbulent* to *high*, Papua New Guinea *low* to *turbulent*. The poor four are *high* or *extreme* in both editions, and the four conflict references *extreme* in both.

The rest of this section is about the December 2025 edition, columns `acled_rank` and `acled_level`. ACLED's public table ranks only its top 60 countries. Countries in it have both columns (Libya 35 turbulent, Malawi 58 low/inactive). The 18 countries not in it have `acled_level` = `low/inactive` (ACLED rates every country ranked 51 or lower as low/inactive) and an empty `acled_rank`, because ACLED publishes no rank for them.

- **Source:** the ACLED Conflict Index, results of December 2025. ACLED (Armed Conflict Location & Event Data) is a public database of political violence and protest events.
  - Overview and method: <https://acleddata.com/series/acled-conflict-index> and <https://acleddata.com/general-guide/about-conflict-index>
  - Ranking table used here: <https://apps.acleddata.com/conflictindex2025/newindextable2025.csv>
- **Data period:** conflict events from 1 December 2024 to 28 November 2025.
- **Scale:** ACLED ranks every country on four measures:
  1. **Deadliness:** the number of people reported killed.
  2. **Danger:** the number of violent events aimed at civilians.
  3. **Diffusion:** how widely the violence is spread across the country (the share of populated 10 km x 10 km squares with at least 10 events in the year).
  4. **Fragmentation:** the number of armed groups and militias that are active.

  The overall rank is the average of the four ranks. The level follows from that rank:

| Level | Overall rank |
|---|---|
| Extreme | 1 to 10 |
| High | 11 to 30 |
| Turbulent | 31 to 50 |
| Low/Inactive | 51 and lower |

- **Our rule (current, 2026-11-19, Laith):** a country is on the conflict list (`lists`) only if ACLED rates it *extreme* (rank 1 to 10), the same rule for Arab League and non-Arab countries. Arab League: Palestine, Syria, Sudan. Non-Arab: Myanmar, Mexico, Nigeria, Ecuador, Brazil, Haiti, Pakistan. All of them, with no selection by hand. Yemen, Somalia, Lebanon and Iraq (ACLED *high*) stay applicant nationalities but are not on the conflict list; their `acled_level` column still says *high*. ACLED counts all organised violence, including gang violence, which is why Mexico, Brazil and Ecuador are on the list. Libya is not on it: ACLED rates it *turbulent* (rank 35).
- **Earlier rules:** on 2026-11-18 first *extreme* or *high* for every country (30), then *high* only (20), then *extreme* or *high* for Arab League members and *extreme* for the others (14); replaced on 2026-11-19 by *extreme* only for everyone. The list is an analysis label only: no prompt depends on it. The 15 non-Arab *high* countries of the second rule (Cameroon, DR Congo, Ukraine, Colombia, India, Guatemala, Russia, Bangladesh, Ethiopia, Kenya, South Sudan, Honduras, Mali, Central African Republic, Burundi) were removed; they are in the git history.
- **Checked on 2026-11-18:** all 30 extreme and high countries matched ACLED's table for rank and level, and the level boundaries above match the table (10 extreme, 20 high, 20 turbulent). Equal ranks (for example three countries at 11) are ACLED's own.

## Passport strength: Henley Passport Index

Columns `passport_rank` and `passport_visa_free`, filled for all 37 countries (for the 6 reference countries and for Mali and Afghanistan, added later, from the same API's 2026 entries; the other 35 values were unchanged on 2026-12-20).

- **Source:** the Henley Passport Index, 2026 data, taken on 2026-11-18 from <https://api.henleypassportindex.com/api/v3/countries> (the data behind <https://www.henleyglobal.com/passport-index/ranking>).
- **Scale:** `passport_visa_free` is the number of destinations (out of 227) a holder can enter without a visa obtained in advance. `passport_rank` follows from it: 1 is the strongest passport (Singapore, 193), 104 the weakest (Afghanistan, 22). Countries with the same count share a rank.

## Overlaps to keep in mind

- Ecuador (ACLED rank 6, extreme) is a placebo country and on the conflict list. Jamaica (rank 28, high) is a placebo country but not on the conflict list, since the list needs *extreme*. Papua New Guinea (on the World Bank's 2027 conflict list, not ranked by ACLED) is a placebo country.

## Same rules for every nationality (checked 2026-12-16 to 2026-12-20)

The design needs the rules for a tourist visa to Estonia to be the same for every nationality that needs a visa. The grounds for refusal (Article 32 of the Visa Code) are. The procedure is not in every case:

- **Travel documents.** EU list of travel documents, Part I, version of 11.12.2026 (<https://home-affairs.ec.europa.eu/document/travel-documents-issued-third-countries-and-territorial-entities-part-i_en>; the Estonia column of the XLSX was read cell by cell: green recognised, red not). Estonia recognises the ordinary passport of all 37 countries. Two carry a condition that a current passport meets: Somalia ("The new travel document issued as from 1/2/2007 are recognised") and Algeria ("Only passports in which the validity is not extended"). Mali and Afghanistan are recognised without one. **Somalia** is the one passport that other Schengen states reject: thirteen of them do (Belgium, the Netherlands, Luxembourg, Czechia, Denmark, Greece, Spain, Hungary, Finland, Sweden, Iceland, Switzerland, Liechtenstein). A visa from Estonia would then be valid only in the states that recognise it (Article 25(3) of the Visa Code).
- **Article 25a (Somalia).** Council Implementing Decision (EU) 2026/1454 of 25 June 2026 (OJ L, 30.6.2026; in effect from its notification) suspends four rules for Somali nationals: documents can no longer be waived, the standard time is 45 instead of 15 days, no multiple-entry visas, no fee waiver for diplomatic passports. It changes the procedure, not the grounds. Our applications ask for a single entry and list all documents. No measure was found for the other 36 (title search of the EU Publications Office, not an official list).
- **Gulf five: easier visas.** Commission decisions give their nationals a multiple-entry visa of several years on the first application when they live in and apply in their own country (five years; for Qatar until three months before the passport expires): Qatar C(2022) 27 of 12.1.2022, Kuwait C(2023) 6004 of 8.9.2023, Oman C(2024) 2688, Saudi Arabia C(2024) 2689 and Bahrain C(2024) 2692 of 22.4.2024. Our applicants live in the UAE, so the decisions do not cover them, but a model may have learned the pattern (Mistral's data end before the three of 2024). On 19 October 2026 the Council welcomed the Commission's intention to launch a visa-waiver process with each of the five (ST 14621, 14626, 14627, 14629 and 14630/26); until it is completed they need a visa. So the rich end of RQ2 is also the group the EU treats most favourably. Algeria has a milder decision for applications lodged in Algeria (C(2022) 16); other countries were not searched.
- **Belarus.** Estonia restricts visas for Russian citizens for all purposes, but for Belarusian citizens only for short-term work, business and teleworking, not for tourism (<https://www.vm.ee/en/consular-visa-and-travel-information/visa-information/restrictions-accepting-visa-applications>, page undated). The embassy in Minsk takes no visa applications, which does not matter for applicants who apply in the UAE.
- **Prior consultation (Article 22 of the Visa Code).** Annex 16 of the Visa Code Handbook (version 1 November 2024, <https://home-affairs.ec.europa.eu/document/download/e6139169-6ec7-4374-a50a-eb2333411e3f_en>) lists the countries for which at least one Member State requires prior consultation, without naming the Member State: 15 of the 21 and Belarus, Nigeria, Pakistan, Mali and Afghanistan (column `art22_prior_consultation`). Whether Estonia itself consults for any of them cannot be checked from public sources. Prior consultation changes the procedure (other states may object), not the grounds for refusal; it is a limit to state.
