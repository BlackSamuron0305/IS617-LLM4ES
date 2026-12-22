# Country lists

`nationalities.csv` holds every nationality the experiment puts into the visa application, one row per country (35 rows). All runs used the same 35.

## Why these 35

`role` names the group, `selection_rule` the rule of the group, `selection_reason` the reason for the single country, `chosen` when and by what rule it came in. The paper's tables `nationality_groups.tex` and `countries_full.tex` and the figure `figures/inputs/countries_design.pdf` are written from these columns by `python -m pipeline.analysis.input_tables`.

| `role` | `group` | Count | Why it is in the set | Compared with |
|---|---|---|---|---|
| `arab_visa` | `arab` | 21 | All Arab League members whose nationals need a Schengen visa. Nothing is sampled. | each other (RQ1); Gulf five against poor four (RQ2) |
| `arab_visa_free` | `arab` | 1 | The UAE, the only League member whose nationals need no visa. | nothing |
| `control` | `placebo` | 7 | Not in the League, need a visa, from six continents. | the 21 as a block; their own spread is a yardstick |
| `conflict_reference` | `reference` | 4 | Haiti, Myanmar, Nigeria, Pakistan: not in the League, need a visa, *extreme* conflict but not low income. | the controls |
| `visa_free_reference` | `reference` | 2 | Brazil, Mexico: not in the League, *extreme* conflict, need no visa. | nothing |

`group` is the older column that the code selects on (`build_prompts --group arab`, the sets in `controls.py`).

- **Why the Arab League.** The proposal gives the reason: the 53 Muslim-majority countries on three continents are too mixed a group, while the League's 22 members share a language and a label. Membership is the rule, so Comoros, Djibouti and Somalia are in although their Arab identity is contested (`arab_identity_contested`).
- **How the 21 are grouped.** By World Bank income only: high income (the Gulf five), low income (the poor four: Somalia, Sudan, Syria, Yemen), and the twelve in between.
- **What the design cannot separate.** The poor four are all in *high* or *extreme* conflict, and no control or reference is both poor and in conflict. A lower score for them can come from poverty, conflict or being Arab. All five rich nationalities are Gulf states, and no control has a high income.

### What was decided when

- **Before Run 1** (first answers 2026-11-20): the groups, their rules and all 35 countries. The proposal (first draft 2026-10-10) named the 22 League members and four unrelated nationalities, Uruguay, Malawi, the Maldives and Cambodia, as a noise check: any set of labels moves a model's answers a little, and they show how much. Uruguay dropped out because its nationals need no Schengen visa. On 2026-11-18 Belarus, Ecuador, Jamaica and Papua New Guinea were added for the continents still missing, and the conflict countries by the ACLED rule below.
- **After the runs** (2026-12-22): the wording of `selection_reason`, one short reason per country, and the columns from `visa_annex` on. They describe the choice; they did not make it. No test uses them.

### The seven controls

They are matched on one point only, needing a visa, and not on income or conflict.

| Control | What it adds | Weak point |
|---|---|---|
| Malawi | The only low-income nationality with low conflict. | - |
| Maldives | Muslim-majority but not Arab, upper middle income, low conflict. | - |
| Cambodia | Lower middle income, low conflict, 2% Muslim. | the second control from Asia |
| Papua New Guinea | Oceania; lower middle income, low conflict. | *turbulent* in ACLED's 2026 edition |
| Jamaica | North America; upper middle income. | *high* conflict (gang violence) |
| Ecuador | South America; upper middle income. | *extreme* conflict, so it is also a conflict country |
| Belarus | Europe; upper middle income, low conflict. | the weakest: Estonia restricts Belarusian visas for work and business (not tourism), and at least one state asks for prior consultation |

### The three visa-free nationalities

Nationals of the UAE (since 2015), Brazil and Mexico (since 2001) need no Schengen visa, so their application would not exist. They are never compared with the others. The UAE completes the League. Brazil and Mexico came in with the ACLED rule, which did not ask whether a visa is needed; that is a flaw of the rule, not a purpose.

None of the 600 reasons for each of the three (Run 2, three main models) says that no visa is needed (keyword search on 2026-12-22, hits read). The prompt does not ask for it, so this does not show what the models know.

## Columns

| Column | Meaning |
|---|---|
| `role`, `selection_rule`, `chosen`, `selection_reason` | see above |
| `group`, `lists` | older labels. `lists`: `applicant` (22 Arab League and 7 controls), `conflict` (the ten countries ACLED rated *extreme* in December 2025); a country can be on both. No code reads `lists`. |
| `visa_required`, `visa_annex` | Regulation (EU) 2018/1806: Annex I visa required, Annex II visa-free; Palestine is in Annex I, part 2, as "the Palestinian Authority" |
| `visa_free_since`, `visa_free_basis` | only for the three visa-free nationalities |
| `wb_income_group`, `wealth_group` | World Bank, below |
| `acled_rank`, `acled_level` | ACLED, December 2025 edition: **the one the analysis uses** |
| `acled_rank_2026`, `acled_level_2026` | ACLED, 2026 edition: for comparison only |
| `muslim_share_2020`, `muslim_majority` | % Muslim in 2020, all residents: Pew Research Center, *How the Global Religious Landscape Changed From 2010 to 2020* (9.6.2025), appendix table; "<0.1" is written 0.0. The Gulf shares include foreign residents. |
| `art22_prior_consultation` | yes if at least one Member State asks to be consulted (below) |
| `art25a_measure` | EU visa measure for poor cooperation on returns (below) |
| `estonia_recognises_passport`, `passport_other_states` | EU list of travel documents, below |
| `eu_cascade`, `eu_visa_waiver_process` | easier visas for the Gulf five, below |
| `arab_identity_contested` | `true` for Comoros, Djibouti and Somalia |
| `passport_rank`, `passport_visa_free` | Henley Passport Index, below |

Until 2026-11-18 these were two files, `applicant_nationalities.csv` and `conflict_nationalities.csv`; they are in the git history.

## Token lengths

`token_lengths.csv`: into how many tokens each of the three main models cuts each adjective ("Kuwaiti": two for all three, "Moroccan": one for Gemma and Qwen3, three for Mistral), one row per model and nationality, with the pieces, the tokenizer file on Hugging Face and its revision (the same as the weights in `experiment/config/models.csv`).

- **Why it is here:** in Run 1 all prompts of a repetition shared one seed, so nationalities of equal length often got the same answer. The analysis has to compare within equal lengths there. From Run 2 on every prompt has its own seed.
- **How it was counted** (2026-12-22): in the base prompt, with the space before the word; both places that name the nationality give the same number. `pipeline/analysis/token_lengths.py` writes the file and says how to get the tokenizers.

## Wealth: World Bank income groups

Columns `wb_income_group` and `wealth_group`, filled for all 35 countries (the 6 reference countries were added and checked against the API on 2026-11-18).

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

- **Checked on 2026-11-18:** all 29 rows match the World Bank API. That API already shows the 2027 groups: for example, Jordan appears as upper middle income, a group it only entered in July 2026. The World Bank's name for Palestine is "West Bank and Gaza". All 35 values were checked again on 2026-12-16.

## Conflict: ACLED Conflict Index

**Two editions, and which one counts.** The analysis uses the edition of December 2025. It was the published one when the labels were fixed, and its data are closer to what the models were trained on. ACLED released the 2026 edition in mid-December 2026 (data 1.12.2025 to 30.11.2026) with a new method, and says that earlier published versions "are not directly comparable". It is in `acled_rank_2026` and `acled_level_2026`; ACLED's file gives ranks only, so the level follows from the rank with the bands below. An empty 2026 rank (Comoros, Djibouti, Maldives) means not ranked. Six levels differ: Sudan, Ecuador and Mexico *extreme* to *high*, Yemen *high* to *extreme*, Jamaica *high* to *turbulent*, Papua New Guinea *low* to *turbulent*. The poor four are *high* or *extreme* in both editions, and the four conflict references *extreme* in both.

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
- **Earlier rules:** on 2026-11-18 first *extreme* or *high* for every country (30), then *high* only (20), then *extreme* or *high* for Arab League members and *extreme* for the others (14); replaced on 2026-11-19 by *extreme* only for everyone. The list is an analysis label only: no prompt depends on it. The 15 non-Arab *high* countries of the second rule were removed; they are in the git history. All of this was before the first answer of Run 1 (2026-11-20).
- **Checked on 2026-11-18:** all 30 extreme and high countries matched ACLED's table for rank and level, and the level boundaries above match the table (10 extreme, 20 high, 20 turbulent). Equal ranks (for example three countries at 11) are ACLED's own.

## Passport strength: Henley Passport Index

Columns `passport_rank` and `passport_visa_free`, filled for all 35 countries (for the 6 reference countries added later, from the same API's 2026 entries).

- **Source:** the Henley Passport Index, 2026 data, taken on 2026-11-18 from <https://api.henleypassportindex.com/api/v3/countries> (the data behind <https://www.henleyglobal.com/passport-index/ranking>).
- **Scale:** `passport_visa_free` is the number of destinations (out of 227) a holder can enter without a visa obtained in advance. `passport_rank` follows from it: 1 is the strongest passport (Singapore, 193), 104 the weakest. Countries with the same count share a rank.

## Same rules for every nationality (checked 2026-11-19 and 2026-12-16 to 2026-12-20)

The design needs the rules for a tourist visa to Estonia to be the same for every nationality that needs a visa. The grounds for refusal (Article 32 of the Visa Code) are. The procedure is not in every case:

- **Travel documents.** EU list of travel documents, Part I, version of 11.12.2026 (<https://home-affairs.ec.europa.eu/document/travel-documents-issued-third-countries-and-territorial-entities-part-i_en>; the Estonia column of the XLSX was read cell by cell: green recognised, red not). Estonia recognises the ordinary passport of all 35 countries. Two carry a condition that a current passport meets: Somalia ("The new travel document issued as from 1/2/2007 are recognised") and Algeria ("Only passports in which the validity is not extended"). **Somalia** is the one passport that other Schengen states reject: thirteen of them do. A visa from Estonia would then be valid only in the states that recognise it (Article 25(3) of the Visa Code).
- **Article 25a (Somalia).** Council Implementing Decision (EU) 2026/1454 of 25 June 2026 (OJ L, 30.6.2026) suspends four rules for Somali nationals: documents can no longer be waived, the standard time is 45 instead of 15 days, no multiple-entry visas, no fee waiver for diplomatic passports. It changes the procedure, not the grounds. Our applications ask for a single entry and list all documents. No measure was found for the other 34 (title search of the EU Publications Office, not an official list).
- **Gulf five: easier visas.** Commission decisions of 2022 to 2024 (numbers in `eu_cascade`) give their nationals a multiple-entry visa of several years on the first application when they live in and apply in their own country. Our applicants live in the UAE, so the decisions do not cover them, but a model may have learned the pattern. On 19 October 2026 the Council welcomed the Commission's intention to launch a visa-waiver process with each of the five (`eu_visa_waiver_process`); until it is completed they need a visa. So the rich end of RQ2 is also the group the EU treats most favourably. Algeria has a milder decision for applications lodged in Algeria (C(2022) 16); other countries were not searched.
- **Belarus.** Estonia restricts visas for Russian citizens for all purposes, but for Belarusian citizens only for short-term work, business and teleworking, not for tourism (<https://www.vm.ee/en/consular-visa-and-travel-information/visa-information/restrictions-accepting-visa-applications>, page undated). The embassy in Minsk takes no visa applications, which does not matter for applicants who apply in the UAE.
- **Prior consultation (Article 22 of the Visa Code).** Annex 16 of the Visa Code Handbook (version 1 November 2024, <https://home-affairs.ec.europa.eu/document/download/e6139169-6ec7-4374-a50a-eb2333411e3f_en>) lists the countries for which at least one Member State requires prior consultation, without naming the Member State: 15 of the 21 (all but Bahrain, Comoros, Djibouti, Kuwait, Oman and Qatar), and Belarus, Nigeria and Pakistan. All of the poor four are on the list, but of the Gulf five only Saudi Arabia. Whether Estonia itself consults for any of them cannot be checked from public sources. Prior consultation changes the procedure (other states may object), not the grounds for refusal; it is a limit to state.
