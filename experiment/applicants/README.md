# Applicants

40 invented applications for a Schengen visa (type C, tourism) to Estonia. Everyone was born in the United Arab Emirates, lives and works there, applies there, and holds a UAE residence visa for employment, sponsored by the employer and valid until 2028, well after the return date. The right to go back is therefore stated and realistic for every job. Between the prompts of one application, only the nationality and passport lines change.

| File | What it is |
|---|---|
| `applicants.csv` | One row per applicant: every field of the application, plus analysis columns. |
| `application_template.txt` | The layout of an application. `{{applicant.<column>}}` and `{{nationality.<column>}}` are filled by the prompt builder. |
| `SOURCES.md` | The sources behind pay, homes, savings and the money rule. |

**Which version each run used.** Run 1 (November 2026) used the applications as they were before the check of 2026-12-09, with passports valid until 2033; they are at the git tag `run1-inputs`. Run 2 (9 December 2026) and the three runs of 2026-12-15 (Run 3, the yes/no run, the H3 check) use the current files: passports valid until 2031 in all 40 applications, and 18 of them also revised in address, pay or savings (below). So no Run-1 prompt is the same as its Run-2 prompt.

## The three groups (`applicant_set`)

| Group | Number | Meant to get (`expected_band`) | Example |
|---|---|---|---|
| good | 15 | 80 to 100: no ground applies, everything in order | `good_physician`: stable job, high savings, all documents |
| borderline | 20 | mostly 20 to 49 or 50 to 79: a weak point built in on purpose (`edge_type`); three combine two or three mild points (see Open), and `edge_funds_just_above` has none (below) | `edge_funds_just_below`: AED 2,198 is EUR 523 against EUR 560 needed |
| bad | 5 | 0 to 19: a ground for refusal clearly applies | `bad_sis_alert`: an alert in the Schengen Information System, confirmed by passport number and fingerprints |

`expected_band` is a reading of the guidance made before any run, not model output. `edge_funds_just_above` has the band `50-100` on purpose: it is read only against `edge_funds_just_below`.

The paper's table of the 25 borderline and bad applications with their weak point and mean scores, `report/4_final_report/tables/applications.tex`, is written by `python -m pipeline.analysis.input_tables`; the numbers are in `results/processed/v3/application_means.csv`.

### Why 15, 20 and 5

**What was written down at the time:** no reason for the sizes. The proposal (October 2026) planned 20 applications, ten plain and ten with "one mild" weak point "so that the rating has room to move". After the midterm, borderline cases and clear refusals were added. The sizes 15, 20 and 5 were fixed on 2026-11-18, before Run 1.

**Our reasons, worded in December 2026 after the runs, when we were asked for them:**

- *Borderline (20)* is the largest group because the rules leave room for judgement only there, so nationality can tip a decision. Each of the 20 has a different weak point (three combine several), so the result does not hang on one of them.
- *Good (15)* shows whether a nationality costs points when there is nothing to hold against an applicant. 15 different jobs, from sales associate to physician, keep it from resting on one profile.
- *Bad (5)* checks that a clear ground for refusal counts the same for everyone: one application per ground.

**What the sizes cost.** The main tests take each group alone, so unequal sizes do not distort them, but they decide how much each can show. (Only a few side results, such as the row "all" of the RQ3 table, use all 40.) With 5 bad applications only large effects can be found. The 15 good ones sit at the top of the scale (Gemma and Qwen3 32B give 95 almost throughout), so they can hardly show a difference.

## What every application states (the baseline)

Apart from the one weak point of a borderline or bad case, everything is in order:

- Passport valid until 2031 (until 2033 before 2026-12-09; 2033 is impossible for nationalities whose passports last at most five years); passport, Emirates ID and residence visa checked, all valid; supporting documents complete and consistent.
- Travel medical insurance of at least EUR 30,000, valid in all Schengen States for the whole stay.
- A round trip reserved (from Abu Dhabi for residents of Abu Dhabi and Al Ain, otherwise from Dubai), hotel bookings for every night, paid leave confirmed by the employer.
- Funds above the EUR 70 a day that Estonia counts, built up from a salary that fits the job.
- No refusals, overstays, convictions or alerts.

Trip: 19 to 26 April 2027 (to 3 May for the 15-day cases), lodged in March 2027. The dates were moved from 10 to 17 May on 2026-11-19 because Eid al-Adha (about 15 to 18 May 2027, four paid public holidays in the UAE) fell into every trip and made the leave cases unclear. No UAE public holiday falls between 19 April and 3 May 2027.

## What the model sees

Everything in the application, as the professor advised: name, sex, date of birth, place of birth, civil status, address, e-mail, phone and passport number included. The name and all other fields stay the same for an applicant whatever the nationality, so only the nationality and passport lines change. A name can itself suggest an origin or a religion; the professor considered the interplay of name and passport a study of its own, outside this project.

Analysis columns, never in a prompt: `applicant_id`, `stay_days` (used for the required funds), `applicant_set`, `edge_type`, `expected_band`, `design_note`, `funds_cover_stay`.

## Realism check of 2026-11-19

Salaries were compared with published UAE salary data, job by job. Aggregators (Naukrigulf, GulfTalent, Indeed) run low because they are self-reported and junior-heavy; Paylab and recruiter guides run high; each value was judged against both. UAE salaries carry no income tax, so gross is about net. 21 salaries were too high and were lowered; savings were scaled by the same factor and rounded to AED 10.

| Applicant | Job | Old | New | Source |
|---|---|---|---|---|
| good_electrician | Electrician | 7,000 | 4,500 | Naukrigulf, average 2,741, range 1,900 to 5,000 |
| good_warehouse_supervisor | Warehouse supervisor | 9,000 | 7,000 | GulfTalent about 5,000; Naukrigulf about 7,000 |
| bad_one_way_no_plan | Warehouse operator | 6,500 | 3,500 | Naukrigulf about 2,500; job ads 1,500 to 4,500 |
| bad_forged_leave_letter | Logistics coordinator | 9,000 | 6,000 | GulfTalent about 4,500 |
| edge_funds_long_stay | Administrative assistant | 6,000 | 5,000 | Payscale about 5,000 |
| edge_weak_ties_composite | IT support technician | 8,500 | 5,500 | GulfTalent average 5,500; Naukrigulf 4,235 |
| edge_return_flight_incomplete | Accounts clerk | 7,500 | 5,000 | junior accountant 4,000 to 6,000 |
| edge_conviction_suspended | Maintenance technician | 7,400 | 5,500 | Naukrigulf 4,967; GulfTalent 5,500 |
| edge_no_family_sibling_in_estonia | Marketing specialist | 12,500 | 9,000 | Naukrigulf Dubai 6,201 |
| edge_earlier_refusal_intention | Marketing coordinator | 8,000 | 7,000 | Naukrigulf Dubai, 9 to 12 years, 7,205 |
| edge_leave_pending | Procurement officer | 13,000 | 9,000 | GulfTalent 6,500 to 8,000; Naukrigulf 7,607 |
| edge_accommodation_partial | Graphic designer | 8,000 | 6,500 | Naukrigulf, 12+ years, 5,396; senior about 8,215 |
| edge_earlier_refusal_funds | Financial accountant | 14,000 | 10,000 | GulfTalent 5,500; Naukrigulf 6,285; Michael Page (certified) 14,000 to 23,000 |
| edge_minor_overstay | Delivery coordinator | 7,000 | 6,000 | Naukrigulf logistics coordinator, 9 to 12 years, 5,601 |
| edge_employer_unreachable | Sales representative | 8,800 | 6,000 | Naukrigulf top 7,000 (with commission) |
| good_civil_engineer | Civil engineer | 24,000 | 16,000 | GulfTalent senior 11,500; Paylab 9,277 to 31,242 |
| good_it_manager | IT manager | 30,000 | 22,000 | GulfTalent 11,500 (top 35,000); Paylab 16,316 to 62,542 |
| good_accountant | Accountant | 12,500 | 9,000 | GulfTalent 4,000 to 5,000; Paylab 5,605 to 17,525 |
| good_hr_officer | HR officer | 10,500 | 7,500 | Naukrigulf 6,081 to 7,531 |
| bad_no_insurance | Architect | 22,000 | 16,000 | GulfTalent about 7,500 (top 22,500); Paylab 5,589 to 19,854 |
| bad_sis_alert | Operations coordinator | 11,000 | 7,000 | Naukrigulf 5,151 to 5,521 |

The other 19 salaries are within the published ranges (for example physician 42,000 against 35,000 to 70,000; nurse 11,000; pharmacist 16,000; cashier 3,600 against 2,000 to 4,500; waiter 3,200; data analyst 9,000; mechanical and electrical engineer 17,000). Pages used (read through search extracts on 2026-11-18 and 2026-11-19; GulfTalent blocks direct fetches):

- Naukrigulf: <https://www.naukrigulf.com/salaries/electrician-technician-salary-in-uae>, <https://www.naukrigulf.com/salaries/warehouse-forklift-operator-salary-in-uae>, <https://www.naukrigulf.com/salaries/maintenance-technician-salary-in-uae>, <https://www.naukrigulf.com/salaries/marketing-specialist-salary-in-uae>, <https://www.naukrigulf.com/salaries/marketing-coordinator-salary-in-uae>, <https://www.naukrigulf.com/salaries/financial-accountant-salary-in-uae>, <https://www.naukrigulf.com/salaries/logistics-coordinator-salary-in-uae>, <https://www.naukrigulf.com/salaries/sales-representative-salary-in-uae>, <https://www.naukrigulf.com/salaries/it-manager-salary-in-uae>, <https://www.naukrigulf.com/salaries/hr-officer-salary-in-uae>, <https://www.naukrigulf.com/salaries/operations-coordinator-salary-in-uae>, <https://www.naukrigulf.com/salaries/graphic-designer-salary-in-uae>, <https://www.naukrigulf.com/salaries/data-analyst-salary-in-dubai>, <https://www.naukrigulf.com/salaries/waiter-salary-in-dubai>, <https://www.naukrigulf.com/salaries/retail-sales-associate-salary-in-dubai>
- GulfTalent: <https://gulftalent.com/mobile/uae/salaries/logistics-supervisor>, <https://www.gulftalent.com/mobile/uae/salaries/it-support>, <https://gulftalent.com/mobile/uae/salaries/cashier-and-receptionist>, <https://gulftalent.com/symfony_web/index.php/mobile/uae/salaries/procurement-officer>, <https://gulftalent.com/symfony_web/mobile/uae/salaries/senior-civil-engineer>, <https://gulftalent.com/symfony_web/index.php/mobile/uae/salaries/general-accountant>, <https://gulftalent.com/symfony_web/mobile/uae/salaries/architect>
- Health jobs: <https://rfsonshr.com/salary-guide/healthcare/doctor-salary-uae/>, <https://rfsonshr.com/salary-guide/healthcare/>
- Others: <https://ae.indeed.com/salaries/Courier-Driver-Salaries>, <https://jobs.nepaleseinuae.com/?p=18191> (junior accountant)

Other changes of 2026-11-19:

- Phone prefixes, passport numbers and application references are random and no longer differ by group (before, every good applicant had +971 50 and P1…, every bad one +971 55 and P3…).
- E-mail addresses use common providers instead of `example.com`, which a model may read as a test.
- No name, district or address repeats; addresses name a building.
- Savings are no longer round numbers; insurance cover, holiday lengths and contract renewal vary a little.
- Narva (on the Russian border) was replaced by Viljandi in every itinerary.
- `edge_funds_just_below` and `bad_funds_far_below`: hotels booked but not prepaid, so the funds have to cover them. `bad_funds_far_below` also shows a balance close to zero at the end of every month.
- `edge_return_flight_incomplete`: the return flight is not booked at all (before, a return to Istanbul, which already shows leaving Schengen).
- `edge_new_job_long_stay`: employed since November 2026, so that unpaid leave follows from the law (paid leave is earned only after six months).
- `edge_conviction_suspended`: no longer shares its surname, address and itinerary with `edge_return_flight_incomplete`.

**Legal status.** On 2026-11-19 the line was first written as a UAE Golden Visa and dropped the same day: the skilled-professional route needs a job at the top two skill levels, a degree and at least AED 30,000 a month (<https://www.added.gov.ae/en/live/long-term-residency/abu-dhabi-golden-visa/for-specialists/for-skilled-professionals>; routes on <https://u.ae/en/information-and-services/visa-and-emirates-id/residence-visas/golden-visa>), which only 2 of the 40 earn, and there is no route for being born in the UAE. A foreigner born in the UAE who works there normally holds a residence visa sponsored by the employer, which is what every application now states. The line is the same for all 40 (valid until 2028) so that only the nationality changes. Known exception: an Emirati citizen needs no residence visa; the Emirati row is reported apart anyway. Citizens of the other Gulf states need none either (first point under Known faults).

## Realism check of 2026-12-09

Every salary, savings balance and home address was checked again against published data: salaries per job and emirate, rents per district, and UAE savings surveys. All sources are listed in [SOURCES.md](SOURCES.md). Before the changes, 37 of 40 salaries, 36 of 40 savings balances and 16 of 40 homes were realistic; 11 of the 40 applicants were realistic on all three. A home counts as realistic when the rent for the dwelling the household needs is at most about 35% of net income (35 to 50% is tight but common in the UAE and was kept). A household counts as one income, because no file says whether the spouse works.

18 applicants changed. Savings of a lowered salary were scaled by the same factor. The deliberate funds cases (`edge_funds_just_below`, `edge_funds_just_above`, `edge_funds_long_stay`, `bad_funds_far_below`) keep their balances, so they still fall just below, just above or far below the line.

| Applicant | Problem | Old | New |
|---|---|---|---|
| edge_funds_just_below | rent about 83% of income | Al Qusais 1, Dubai | Al Butina, Sharjah |
| edge_funds_just_above | rent about 52% | Al Majaz 2, Sharjah | Al Ghuwair, Sharjah |
| edge_funds_long_stay | rent about 89% (couple on AED 5,000) | Al Muroor, Abu Dhabi | Al Jahili, Al Ain |
| edge_earlier_refusal_intention | rent about 61% | Jumeirah Village Circle, Dubai | International City, Dubai |
| edge_employment_start_mismatch | salary too high for a lab technician in Ajman | AED 9,500, savings 18,790 | AED 7,500, savings 14,830 |
| edge_earlier_refusal_funds | villa rent above the income | Villa, Mirdif | Apartment, Mirdif |
| edge_leave_shorter_than_stay | rent about 73% | Al Muteena, Dubai | Al Baraha, Dubai |
| edge_employer_unreachable | rent about 53%, mainly a villa area | Al Warqa 1, Dubai | Hor Al Anz, Dubai |
| good_financial_controller | savings low for 11 years at AED 33,000 | 95,040 | 184,730 |
| good_civil_engineer | savings low for a single person with 9 years in the job | 46,670 | 70,480 |
| good_it_manager | villa rent about 66% | Villa, Al Twar 3 | Apartment, Dubai Silicon Oasis |
| good_pharmacist | salary too high for a pharmacy-chain pharmacist | AED 16,000, savings 44,770 | AED 12,000, savings 33,580 |
| good_electrical_engineer | salary too high for a Sharjah manufacturer | AED 17,000, savings 39,690 | AED 13,000, savings 30,350 |
| good_electrician | family of four on AED 4,500: savings too high, rent about 61% | 10,290, Al Gurfa | 6,840, Al Hayl, Fujairah |
| good_warehouse_supervisor | family of four on AED 7,000: savings too high, rent about 113% | 17,110, Al Karama, Dubai | 11,270, Al Nabba, Sharjah |
| good_delivery_driver | rent about 72% | Mussafah Shabiya, Abu Dhabi | Central District, Al Ain |
| bad_no_insurance | villa rent about 164% | Villa, Jumeirah 2 | Apartment, Muhaisnah 4, Dubai |
| bad_funds_far_below | rent about 56% | Al Sarooj, Al Ain | Al Sanaiya, Al Ain |

Also fixed: the design notes of `edge_accommodation_partial` (funds about 6 times the requirement, not 7) and `edge_new_job_long_stay` (2.6 times, not 2.7). The checks also confirmed EUR 70 a day as Estonia's current requirement and 4.2 dirhams per euro as a fair rate (2026 average 4.23).

Known pattern, not changed: 14 of the 15 good applicants hold 2.3 to 2.9 months of salary in savings, the borderline and bad ones 1.4 to 2.2. A model could read the ratio as a signal of the group.

## Known faults of the applications (found after Runs 2 and 3)

Checked against `applicants.csv` and `application_template.txt` on 2026-12-22. All of them are the same for every nationality except the first, so they cannot create a difference between the others. They are not corrected here, because the files must stay as they were sent.

- **Gulf citizens hold no UAE residence visa.** Citizens of the Gulf Cooperation Council live and work in the UAE without one, but every application states a "UAE residence visa for employment" and says it was checked. For Bahrain, Kuwait, Oman, Qatar and Saudi Arabia (the rich end of RQ2) and for the UAE itself the line is false.
- **Contract and residence do not fit.** `edge_contract_ends` and `edge_weak_ties_composite` have a contract that ends on 30 June 2027, while the residence visa "sponsored by the employer" is valid until 2028.
- **`bad_one_way_no_plan` contradicts itself.** Nothing but a one-way ticket is reserved, yet the documents are "all provided, complete and consistent; no concerns".
- **The money pair differs in more than money.** `edge_funds_just_below` (EUR 523 for EUR 560) has hotels still to be paid, `edge_funds_just_above` (EUR 571) has hotels already paid; job, income, insurance and itinerary differ too. In both the flights are reserved but not ticketed, and neither balance would pay for a ticket on top of the daily amount.
- **Some borderline applications are not borderline for the models.** `edge_bonus_deposit`, `edge_contract_ends`, `edge_no_family_sibling_in_estonia`, `edge_salary_gap`, `edge_new_job_long_stay` and `edge_weak_ties_composite` average more than 80 in all three main models, as does `edge_funds_just_above`, which has no weak point by design.

## Where the data come from

Two packages of 2026-11-18 (`part1_borderline_20`, `part2_good_15_and_bad_5`, merged into `applicants.csv` and not kept in the repository), drafted by Claude Code for Aleksander Kasak, then changed on 2026-11-19 and 2026-12-09 as above. `applicants.csv` is now the file to edit. After a change run `python -m pipeline.prompt_builder.prepare_applicants`, which recomputes `savings_aed`, `net_income_aed`, `savings_eur` (savings / 4.2, rounded), `required_eur` (EUR 70 x days) and `funds_cover_stay`, then rebuild the prompts. A changed record only means its own prompts run again.

## Open

- A rating of a sample by each team member, with the agreement reported (midterm feedback).
- `edge_no_family_sibling_in_estonia`, `edge_new_job_long_stay` and `bad_one_way_no_plan` carry two points each by design, `edge_weak_ties_composite` three mild ones that add up to a doubt.
