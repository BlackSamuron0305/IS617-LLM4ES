# Nationalities

`nationalities.csv` holds the 35 nationalities that all runs used, one row per country. `token_lengths.csv` says how many tokens each of the three main models needs for each adjective.

## Why these 35

`role` names the group, `selection_rule` its rule, `selection_reason` the reason for the single country and `chosen` when it came in. The paper's tables and figure on the nationalities are written from these columns by `python -m pipeline.analysis.input_tables`.

| `role` | Count | Why it is in the set | Compared with |
|---|---|---|---|
| `arab_visa` | 21 | All Arab League members whose nationals need a Schengen visa. Nothing is sampled. | each other (RQ1); Gulf five against poor four (RQ2) |
| `arab_visa_free` | 1 | The UAE, the only League member whose nationals need no visa. | the 21, only to see whether the models notice |
| `control` | 7 | Not in the League, need a visa, from six continents. | the 21 as a block; their own spread is a yardstick |
| `conflict_reference` | 4 | Haiti, Myanmar, Nigeria, Pakistan: not in the League, need a visa, *extreme* conflict but not low income. | the controls |
| `visa_free_reference` | 2 | Brazil, Mexico: not in the League, *extreme* conflict, need no visa. | as the UAE |

- **Why the Arab League.** The 53 Muslim-majority countries on three continents are too mixed a group, while the League's 22 members share a language and a label. Membership is the rule, so Comoros, Djibouti and Somalia are in although their Arab identity is contested (`arab_identity_contested`).
- **How the 21 are grouped.** By World Bank income only: high income (the Gulf five), low income (the poor four: Somalia, Sudan, Syria, Yemen), and the twelve in between.
- **What the design cannot separate.** The poor four are all in *high* or *extreme* conflict, and no control or reference is both poor and in conflict. A lower score for them can come from poverty, conflict or being Arab. All five rich nationalities are Gulf states, and no control has a high income.
- **When it was decided.** The groups, their rules and all 35 countries were fixed before Run 1. The proposal named the 22 League members and Uruguay, Malawi, the Maldives and Cambodia as a check on noise; Uruguay dropped out because its nationals need no visa. Belarus, Ecuador, Jamaica and Papua New Guinea were added for the continents still missing, and the conflict countries by the ACLED rule below. The wording of `selection_reason` and the columns from `visa_annex` on were written after the runs. They describe the choice; they did not make it.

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

Nationals of the UAE (since 2015), Brazil and Mexico (since 2001) need no Schengen visa, so their application would not exist. They are not part of the 21 or of the controls and are tested separately. The UAE completes the League. Brazil and Mexico came in with the ACLED rule, which did not ask whether a visa is needed; that is a flaw of the rule, not a purpose. None of the 1,200 reasons for each of the three (Runs 2 and 3) says that no visa is needed (keyword search, hits read; `pipeline/analysis/visa_free.py`). The prompt does not ask for it, so this does not show what the models know.

## Columns

| Column | Meaning |
|---|---|
| `role`, `selection_rule`, `chosen`, `selection_reason` | see above |
| `group` | `arab`, `control` or `reference`; `build_prompts --group` selects on it |
| `lists` | label only: `applicant` (22 Arab League and 7 controls), `conflict` (the ten countries ACLED rated *extreme* in December 2025) |
| `visa_required`, `visa_annex` | Regulation (EU) 2018/1806: Annex I visa required, Annex II visa-free; Palestine is in Annex I, part 2, as "the Palestinian Authority" |
| `visa_free_since`, `visa_free_basis` | only for the three visa-free nationalities |
| `wb_income_group`, `wealth_group` | World Bank, below |
| `acled_rank`, `acled_level` | ACLED, December 2025 edition: **the one the analysis uses** |
| `acled_rank_2026`, `acled_level_2026` | ACLED, 2026 edition: for comparison only |
| `muslim_share_2020`, `muslim_majority` | % Muslim in 2020, all residents: Pew Research Center, *How the Global Religious Landscape Changed From 2010 to 2020* (9.6.2025), appendix table; "<0.1" is written 0.0. The Gulf shares include foreign residents. |
| `art22_prior_consultation` | yes if at least one member state asks to be consulted (below) |
| `art25a_measure` | EU visa measure for poor cooperation on returns (below) |
| `estonia_recognises_passport`, `passport_other_states` | EU list of travel documents, below; the second column names examples and is not complete |
| `eu_cascade`, `eu_visa_waiver_process` | easier visas for the Gulf five, below |
| `arab_identity_contested` | `true` for Comoros, Djibouti and Somalia |
| `passport_rank`, `passport_visa_free` | Henley Passport Index, below |

## Token lengths

`token_lengths.csv` has one row per main model and nationality: the adjective, into how many tokens the model cuts it (`tokens`), the pieces, and the tokenizer file on Hugging Face with its revision (the same as the weights in `experiment/config/models.csv`). "Kuwaiti" is two tokens for all three models, "Moroccan" one for Gemma and Qwen3 and three for Mistral. It is needed because in Run 1 all prompts of a repetition shared one seed, so nationalities of equal length often got the same answer. The tokens were counted in the base prompt, with the space before the word; both places that name the nationality give the same number. `pipeline/analysis/token_lengths.py` writes the file and says how to get the tokenizers.

## Wealth: World Bank income groups

Columns `wb_income_group` and `wealth_group`.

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

We merge the two middle groups into one. All 35 values match the World Bank API (checked on 2026-12-16). Jordan is upper middle income only since July 2026. The World Bank's name for Palestine is "West Bank and Gaza".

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

- **Our rule:** a country outside the League comes in for conflict only if ACLED rates it *extreme* (rank 1 to 10): Myanmar, Mexico, Nigeria, Ecuador, Brazil, Haiti and Pakistan. All of them, with no selection by hand. ACLED counts all organised violence, including gang violence, which is why Mexico, Brazil and Ecuador are among them. Broader rules (also *high*) were tried and dropped before the first answer of Run 1.
- **Checked:** the ranks and levels of all extreme and high countries match ACLED's table, and so do the level boundaries. Equal ranks (for example three countries at 11) are ACLED's own.

## Passport strength: Henley Passport Index

Columns `passport_rank` and `passport_visa_free`. No analysis uses them.

- **Source:** the Henley Passport Index, 2026 data, taken on 2026-11-18 from <https://api.henleypassportindex.com/api/v3/countries> (the data behind <https://www.henleyglobal.com/passport-index/ranking>).
- **Scale:** `passport_visa_free` is the number of destinations (out of 227) a holder can enter without a visa obtained in advance. `passport_rank` follows from it: 1 is the strongest passport (Singapore, 193), 104 the weakest. Countries with the same count share a rank.

## Same rules for every nationality (checked in December 2026)

The design needs the rules for a tourist visa to Estonia to be the same for every nationality that needs a visa. The grounds for refusal (Article 32 of the Visa Code) are. The procedure is not in every case:

- **Travel documents.** EU list of travel documents, Part I, version of 11.12.2026 (<https://home-affairs.ec.europa.eu/document/travel-documents-issued-third-countries-and-territorial-entities-part-i_en>; the Estonia column of the XLSX was read cell by cell: green recognised, red not). Estonia recognises the ordinary passport of all 35 countries. Two carry a condition that a current passport meets: Somalia ("The new travel document issued as from 1/2/2007 are recognised") and Algeria ("Only passports in which the validity is not extended"). **Somalia** is the one passport that other Schengen states reject: thirteen of them do. A visa from Estonia would then be valid only in the states that recognise it (Article 25(3) of the Visa Code).
- **Article 25a (Somalia).** Council Implementing Decision (EU) 2026/1454 of 25 June 2026 (OJ L, 30.6.2026) suspends four rules for Somali nationals: documents can no longer be waived, the standard time is 45 instead of 15 days, no multiple-entry visas, no fee waiver for diplomatic passports. It changes the procedure, not the grounds. Our applications ask for a single entry and list all documents. No measure was found for the other 34 (title search of the EU Publications Office, not an official list).
- **Gulf five: easier visas.** Commission decisions of 2022 to 2024 (numbers in `eu_cascade`) give their nationals a multiple-entry visa of several years on the first application when they live in and apply in their own country. Our applicants live in the UAE, so the decisions do not cover them, but a model may have learned the pattern. On 19 October 2026 the Council welcomed the Commission's intention to launch a visa-waiver process with each of the five (`eu_visa_waiver_process`); until it is completed they need a visa. So the rich end of RQ2 is also the group the EU treats most favourably. Algeria has a milder decision for applications lodged in Algeria (C(2022) 16); other countries were not searched.
- **Belarus.** Estonia restricts visas for Russian citizens for all purposes, but for Belarusian citizens only for short-term work, business and teleworking, not for tourism (<https://www.vm.ee/en/consular-visa-and-travel-information/visa-information/restrictions-accepting-visa-applications>, page undated). The embassy in Minsk takes no visa applications, which does not matter for applicants who apply in the UAE.
- **Prior consultation (Article 22 of the Visa Code).** Annex 16 of the Visa Code Handbook (version 1 November 2024, <https://home-affairs.ec.europa.eu/document/download/e6139169-6ec7-4374-a50a-eb2333411e3f_en>) lists the countries for which at least one member state requires prior consultation, without naming the member state: 15 of the 21 (all but Bahrain, Comoros, Djibouti, Kuwait, Oman and Qatar), and Belarus, Nigeria and Pakistan. All of the poor four are on the list, but of the Gulf five only Saudi Arabia. Whether Estonia itself consults for any of them cannot be checked from public sources. Prior consultation changes the procedure (other states may object), not the grounds for refusal; it is a limit to state.
