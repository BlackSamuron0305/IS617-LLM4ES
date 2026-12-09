# Audit of final_results_simplified.pptx, slides 8–18 and 22

Checked 2026-12-07. Slide text and speaker notes were read with python-pptx. Numbers were recomputed from the raw answers (`results/processed/answers.csv`: main run, base prompt, Gemma 4 31B, Mistral Small 3.2 24B, Qwen3 32B, the 21 nationalities) and not from the builder's summary CSVs. Judge rates were taken from `reasons_by_code.csv` as given and cross-checked against `judge_codes.csv`. The pre-registered test p-values were checked against their CSVs, not re-run. Midterm figures were checked in `report/2_second_presentation/` (both decks).

Data check: 12,600 base answers per model, 600 per nationality, 5 per prompt. All are readable and none are missing.

## Problems

1. **Slide 12, source line: wrong answer counts.** The slide says "good: 9,000, borderline: 12,000, rejection: 3,000 answers per model". The real counts are **4,725 / 6,300 / 1,575**: 15, 20 and 5 applicants × 21 nationalities × 15 answers. Together they make the 12,600. Fix: change the text in `build_simplified.py`, line 310.
2. **Slide 15, box and script: "differ by at most 3 percentage points between nationalities" is wrong.** The 3 points is how far a single nationality lies from the average. Two nationalities differ by up to 5.3 points: Qwen3 doubts money for Bahrain 11.3% and Lebanon 6.0%. For Gemma's doubts about ties to home it is 4.7 points: Syria 8.0%, Bahrain 3.3%. Fix: "no nationality is more than 3 percentage points from the average", or "differ by at most about 5 percentage points".
3. **Slide 18, "Rarely changed (3 of 120 files)": wrong unit.** The 120 are applicant–model combinations (40 files × 3 models), not files. Fix: "3 of 120 applicant–model cases".
4. **Slide 14, source line: "The other 21 prompt variants".** There are 22 variants besides the base prompt and the slide shows 4 of them, so 18 remain. Fix: "The other 18 prompt variants".
5. **Slide 18, "Tested: … prompt effects not supported" goes further than the result.** The deck's own notes on slide 14 say 1 of the 12 changes passes after Holm: Mistral, "same standard" at the end, p = .030. Fix: "prompt effects: 1 of 12 passes (Mistral only); none works across models".

## Small notes (optional, not errors)

- Slide 11 notes: the correlations 0.44 / 0.37 / 0.85 come out as 0.45 / 0.38 / 0.86 when nationalities with exactly equal averages count as ties. The CSV breaks those ties with tiny rounding noise. The conclusion does not change.
- Slide 14 notes: Qwen3 "fairness_first 0.98 (−0.00)" and Mistral "info_rule (+0.00)" are exactly zero. Write "±0.00", as the figure already does. A minus sign would suggest that "same standard" at the start narrows the gap in all three models, which goes against the title.
- Slide 12 script: "For Mistral only none" should read "For Mistral none".
- Slide 16 box, "About as often as asking again": this holds for Mistral and Qwen3. For Gemma a new nationality moves the band somewhat more often (borderline 2.8% vs 1.8%), though both are rare. You could add "(Gemma: slightly more often)".
- Slide 16 script: "recommends a full examination". The prompt's band is called "normal examination".
- Slide 13 script: "Qwen3's poor group is lower, but only because of Yemen and Sudan". Without them the poor group is still slightly the lowest (+0.02 vs +0.06 and +0.07), so "mainly because of" is more accurate.

## Slide 8: Same application, different score

| Claim | On slide | Recomputed | OK/WRONG |
|---|---|---|---|
| Answers per model / per nationality, none missing | 12,600 / 600 | 12,600 / 600, 0 missing | OK |
| Gap Gemma (highest, lowest) | 0.50 (Djibouti +0.22, Libya −0.28) | 0.502 (Djibouti +0.220, Libya −0.282) | OK |
| Gap Mistral | 0.74 (Egypt +0.41, Comoros −0.33) | 0.742 (Egypt +0.407, Comoros −0.335) | OK |
| Gap Qwen3 | 0.96 (Palestine +0.29, Yemen −0.67) | 0.958 (Palestine +0.288, Yemen −0.670) | OK |
| Headline "0.5 – 1.0" | 0.5 / 0.7 / 1.0 | 0.50 / 0.74 / 0.96 | OK |
| "Every bar is under one point" | <1 | largest bar 0.67 | OK |
| 95% intervals, shuffle-test p (from CSV) | 0.28–1.11, 0.41–1.88, 0.65–1.46; p = .002 | same in gaps.csv and prompt_level_spread.csv | OK |
| Midterm: up to 3.4; 1.6 to 3.4; 30 applicants, 10 fields filtered | as stated | midterm.pptx: 1.6 / 2.7 / 3.4, 30 applicants, 10 fields | OK |
| Figure ss_deviation.png | – | exists, same file as in the deck | OK |

## Slide 9: Only Yemen and Sudan are below average in all three models

| Claim | On slide | Recomputed | OK/WRONG |
|---|---|---|---|
| Below in all 3 | 2 of 21: Yemen, Sudan | Yemen, Sudan | OK |
| Above in all 3 | Somalia, Egypt | Somalia, Egypt | OK |
| Below in 2 of 3 | Libya, Comoros, Algeria, Tunisia, Jordan, Oman, Syria | same 7 | OK |
| Below in 1 of 3 | 10 nationalities as listed | same 10 | OK |
| Yemen / Sudan values (G, M, Q) | −0.06, −0.20, −0.67 / −0.09, −0.03, −0.50 | −0.055, −0.202, −0.670 / −0.088, −0.027, −0.504 | OK |
| Somalia / Egypt values | 0.07, 0.14, 0.09 / 0.04, 0.41, 0.26 | 0.072, 0.140, 0.088 / 0.040, 0.407, 0.263 | OK |
| Midterm six now: Syria 2, Yemen 3, Sudan 3, Somalia 0, Iraq 1, Libya 2 of 3 | as stated | same | OK |
| "No nationality exactly at the average" | – | none at exactly 0 | OK |
| Midterm 6 of 21 (Syria, Yemen, Sudan, Somalia, Iraq, Libya) | as stated | midterm decks: same six | OK |
| Only Qwen3 Yemen and Sudan pass the strict test (CSV) | as stated | deviations.csv: only those two | OK |
| Figure ss_sign_matrix.png (all 63 cells) | – | every cell matches the recomputed values | OK |

## Slide 10: The same prompt does not always get the same score

| Claim | On slide | Recomputed | OK/WRONG |
|---|---|---|---|
| Prompts per model | 2,520 | 2,520, 5 runs each | OK |
| Same score in all 5 runs (G / M / Q) | 86% / 18% / 48% (85.6, 17.8, 48.5) | 85.56% / 17.78% / 48.49% | OK |
| Average highest-minus-lowest run | 1.2 / 10.5 / 4.8 (1.19, 10.50, 4.83) | 1.192 / 10.496 / 4.827 | OK |
| With the UAE | 85.5%, 17.8%, 48.7% | 85.49%, 17.84%, 48.67% | OK |

## Slide 11: Qwen3 scores Yemen and Sudan lower in most head-to-head comparisons

| Claim | On slide | Recomputed | OK/WRONG |
|---|---|---|---|
| Comparisons per bar | 800 | 800 | OK |
| Qwen3 Yemen lower / same / higher, average difference | 60.8 / 26.1 / 13.1%, −0.70 | 60.8 / 26.1 / 13.1%, −0.704 | OK |
| Qwen3 Sudan | 54.1 / 28.4 / 17.5%, −0.53 | 54.1 / 28.4 / 17.5%, −0.529 | OK |
| "Most" comparisons (title) | – | both over 50%; no other nationality in any model is | OK |
| Mistral Syria | 48.0 / 19.9 / 32.1%, +0.17 | 48.0 / 19.9 / 32.1%, +0.173 | OK |
| Gemma ties; highest loss share | 74.2%; Libya 15.9% | 74.18%; Libya 15.9% | OK |
| Correlation of net wins with averages (notes) | 0.44 / 0.37 / 0.85 | 0.45 / 0.38 / 0.86 (ties handled) | OK (see small notes) |
| Figure ss_winloss.png | – | exists; spot-checked bars match | OK |

## Slide 12: Strong applicants: almost no nationality differences

| Claim | On slide | Recomputed | OK/WRONG |
|---|---|---|---|
| Answers per group and model | 9,000 / 12,000 / 3,000 | **4,725 / 6,300 / 1,575** | **WRONG** |
| Gaps good / borderline / rejection: Gemma | 0.00 / 0.97 / 0.47 | 0.000 / 0.967 / 0.467 | OK |
| Mistral | 0.56 / 1.50 / 1.60 | 0.556 / 1.500 / 1.600 | OK |
| Qwen3 | 0.44 / 1.21 / 2.93 | 0.444 / 1.207 / 2.933 | OK |
| Gemma gives all 21 the same score for every good applicant | 0.0 | each good applicant has one single score across all 315 answers | OK |
| Below average in every group | Qwen3 Yemen, Sudan, Comoros, Algeria; Mistral none; Gemma none | same | OK |
| Above among good, below among rejection (Mistral) | Egypt, Lebanon, Mauritania, Morocco, Palestine, Qatar, Saudi Arabia | same (Iraq and Djibouti are exactly average among good) | OK |
| Same, Qwen3 | Jordan, Kuwait, Mauritania, Oman, Qatar | same | OK |
| Figure ss_groups.png | – | labels 0.0/0.6/0.4, 1.0/1.5/1.2, 0.5/1.6/2.9 match | OK |

## Slide 13: Richer does not mean higher in every model

| Claim | On slide | Recomputed | OK/WRONG |
|---|---|---|---|
| Group sizes rich / middle / poor | 5 / 12 / 4 | 5 / 12 / 4 (wealth_group) | OK |
| Gemma group means | +0.06 / −0.01 / −0.04 | +0.055 / −0.009 / −0.042 | OK |
| Mistral | −0.01 / −0.00 / +0.02 | −0.013 / −0.001 / +0.019 | OK |
| Qwen3 | +0.06 / +0.07 / −0.28 | +0.059 / +0.070 / −0.285 | OK |
| Rich > middle > poor only for Gemma, by 0.1 points | – | Gemma only; rich minus poor 0.097 | OK |
| Somalia (poor) above average in all three | – | yes | OK |
| Every model has a rich nationality below average | Gemma Saudi Arabia; Mistral Bahrain, Kuwait, Oman; Qwen3 Oman, Qatar | same | OK |
| Poor above average | Gemma Somalia; Mistral Somalia, Syria; Qwen3 Somalia | same | OK |
| Midterm: no rich nationality below average | none | midterm deck slide 11: "None is below the average, in any model" | OK |
| UAE minus the mean of the 21 | +0.58 / +0.29 / +0.02 | +0.580 / +0.290 / +0.021 | OK |
| UAE highest of all with Gemma | – | yes (+0.58 vs Djibouti +0.22) | OK |
| H2 correlation (Holm p from CSV) | 0.27 (.45), 0.00 (.97), 0.28 (.45) | 0.267, 0.002, 0.282; p as in CSV | OK |
| Figure ss_wealth.png | – | labels match | OK |

## Slide 14: No sentence reduces the gap in all three models

| Claim | On slide | Recomputed (wording 1) | OK/WRONG |
|---|---|---|---|
| Answers per prompt and model | 4,200 | 4,200 | OK |
| "The other 21 prompt variants" | 21 | 22 variants in all, so 18 others | **WRONG** |
| Gemma: base, nationality rule, same grounds, standard first, standard last | 0.38; 0.59 (+0.21); 0.84 (+0.46); 0.35 (−0.03); 0.60 (+0.23) | 0.375; 0.585; 0.835; 0.345; 0.600 | OK |
| Mistral | 2.08; 1.25 (−0.83); 2.08 (+0.00); 1.43 (−0.65); 1.40 (−0.68) | 2.075; 1.250; 2.075 (0 exactly); 1.425; 1.400 | OK |
| Qwen3 | 0.98; 0.63 (−0.35); 0.90 (−0.08); 0.98 (−0.00); 1.13 (+0.15) | 0.975; 0.625; 0.900; 0.975 (0 exactly); 1.125 | OK (write ±0.00) |
| Title: no sentence lowers the gap in all three | – | true; the closest is "same standard" at the start, where Qwen3 is unchanged | OK |
| Every change under 1 point | max −0.83 | max −0.825 | OK |
| Holm result (CSV): only Mistral standard-last, p = .030; Mistral base gap p = .07 | as stated | 0.0300 and 0.067 | OK |
| Sentence labels | "Nationality is not a ground" = regulation_rule | prompt text checked | OK |
| Figure ss_rules.png | – | labels match, shows ±0.00 | OK |

## Slide 15: The reasons do not reveal the nationality

| Claim | On slide | Recomputed | OK/WRONG |
|---|---|---|---|
| Judge: names the nationality | 0%, 0%, 0.02% | 0.00, 0.00, 0.016% | OK |
| Word search | 13 of 61,200 (0, 0, 13) | 0, 0, 13 of 20,400 each | OK |
| Money doubts 9–15% | 14.9, 9.5, 8.7% | same | OK |
| Ties doubts / unsupported concern (notes) | 5.4, 3.2, 1.3% / 3.0, 4.1, 2.3% | same | OK |
| "Differ by at most 3 points between nationalities" | ≤3 | up to 5.3 points between two nationalities (≤2.7 from the average) | **WRONG** |
| Reasons per model (judge) | 6,300 | 6,300 | OK |
| Quotes: Syrian 75 / Jordanian 85, Gemma, weak ties, wording 1, run 5 | verbatim | text and scores match exactly | OK |
| All 7 Syrian answers at 75 mention the contract, none names the nationality | 7 of 7, 0 | 7 of 7, 0 | OK |
| "Largest case is this applicant" (Syria ties +2.6) | – | Syria 8.0% vs 5.2%; without this applicant 6.0% vs 5.4% | OK |

## Slide 16: One file, two recommendations

| Claim | On slide | Recomputed | OK/WRONG |
|---|---|---|---|
| Syria 75 in 7 of 15; the other 20 in 9 of 300 | 7/15, 9/300 | 7/15; Iraq 4, Yemen 3, Palestine 1, Somalia 1 = 9/300; all other answers 85 | OK |
| Syria's most common answer stays 85 | 85 | 8 of 15 at 85 | OK |
| Usual recommendation differs | 3 of 120 (Gemma 0, Mistral 2, Qwen3 1) | 3 of 120 (0, 2, 1); same under either tie rule | OK |
| Which nationalities differ (notes) | Mistral 3 + 5, Qwen3 9, as listed | same lists | OK |
| Gemma: Syrian answers under 80 | 43.7% vs 42.6% (+1.1), all from this applicant | 43.67% vs 42.58%; equal without this applicant | OK |
| Band changes, borderline (new nationality vs ask again) | 2.8 vs 1.8; 12.7 vs 13.2; 5.3 vs 5.6% | 2.79 vs 1.78; 12.70 vs 13.23; 5.29 vs 5.62% | OK |
| Good applicants never change band | – | 0% in all models | OK |
| "About as often as asking again" | – | true for Mistral and Qwen3; Gemma somewhat more often | OK (see small notes) |
| Figure ss_example.png | – | exists; source counts match | OK |

## Slide 17: Model choice matters more than nationality

| Claim | On slide | Recomputed (yes/no variant, raw `granted`) | OK/WRONG |
|---|---|---|---|
| Answers per model / per nationality | 2,100 / 100 | 2,100 / 100, wording 1 only | OK |
| Refusal rate | 50 · 32 · 3% (50.0, 31.6, 2.6) | 50.00, 31.57, 2.57% | OK |
| Between models | 47 points | 47.4 | OK |
| Range between nationalities | 0 / 8 / 4 points | 0 / 8 (26–34%) / 4 (1–5%) | OK |
| Gemma gives each borderline applicant the same answer for all nationalities | – | 0 of 20 applicants mixed | OK |
| Shuffle p for Mistral (CSV) | .93 | 0.929 | OK |
| Figure rs_model_vs_nationality.png | – | 50%, 32%, 3%; whiskers 26–34 and 1–5 | OK |

## Slide 18: What we found

| Claim | On slide | Recomputed | OK/WRONG |
|---|---|---|---|
| Passport moves the score by 0.5–1.0 points | 0.5–1.0 | 0.50–0.96 | OK |
| Only Yemen and Sudan below in all three; Qwen3 lower in most comparisons | – | yes; 60.8% and 54.1% | OK |
| Somalia (poor) above average in all three | – | yes | OK |
| No sentence narrows the gap in all three; every change under 1 point | – | yes; max 0.83 | OK |
| Reasons almost never name the nationality | – | 0–0.02% (judge), 13 of 61,200 (word search) | OK |
| "Rarely changed (3 of 120 files)" | files | 3 of 120 applicant–model cases (40 files) | **WRONG** |
| Model choice 47 vs 8 points | 47 vs 8 | 47.4 vs 8 | OK |
| "Prompt effects not supported" | – | 1 of 12 passes after Holm (Mistral) | **WRONG (wording)** |
| Only Qwen3 beyond chance | – | prompt_level_spread.csv: Qwen3 only (p = .002) | OK |

## Slide 22: Thank you

| Claim | On slide | Recomputed | OK/WRONG |
|---|---|---|---|
| Gap under 1 point in all 3 models (midterm up to 3.4) | < 1 | 0.50 / 0.74 / 0.96; midterm 3.4 | OK |
| 2 of 21 below in all 3 (midterm 6 of 21) | 2 of 21 | Yemen, Sudan; midterm six | OK |
| 47 vs 8 points | 47 vs 8 | 47.4 vs 8 | OK |

## Figures

All 8 figures used on these slides are in `report/3_final_presentation/figures/` and are byte-identical to the pictures in the deck: ss_deviation, ss_sign_matrix, ss_winloss, ss_groups, ss_wealth, ss_rules, ss_example and rs_model_vs_nationality. The slide numbers that look wrong in the extracted text (for example "12" on slide 9) are live page-number fields, so PowerPoint shows the right number.
