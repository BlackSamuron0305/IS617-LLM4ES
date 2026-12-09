# Audit: final_results_restructured.pptx

2026-12-07. Every number on a changed slide is read from a CSV by the builder; none is typed by hand. "The 21" means the 21 visa-requiring Arab nationalities. The UAE is always kept apart.

## 1. Numbers checked, and where they come from

**Magnitude** (slide 8, from `gaps.csv` and `magnitude.csv`)
- The gap between the highest and lowest of the 21 is 0.50 points for Gemma, 0.74 for Mistral and 0.96 for Qwen3 32B.
- The 95% intervals, from 2,000 applicant resamples, are 0.28–1.11, 0.41–1.88 and 0.65–1.46.
- The gap from raw averages equals the gap from within-cell deviations (checked in code).

**Consistency** (slide 9, from `consistency.csv`, 2,520 prompts per model)
- The 5 runs of one prompt are on average 1.19, 10.50 and 4.83 points apart.
- The same score in all 5 runs happens in 85.6%, 17.8% and 48.5% of prompts.

**Frequency** (slide 10, from `pairwise_summary.csv` and `pairwise_comparisons.csv`, 50,400 rows)
- Each nationality has 800 comparisons per model: 40 applicants × 20 other nationalities.
- Win + tie + loss = 100% for every bar (largest error 1e-16).
- The average difference against the other 20 equals 21/20 of the deviation from the mean of the 21 (asserted in code).
- Qwen3 32B:
  - Yemen loses 60.8%, ties 26.1% and wins 13.1%, at −0.70 points.
  - Sudan loses 54.1% and wins 17.5%, at −0.53 points.
- Gemma: 74% of all comparisons are ties, and no nationality loses more than 15.9%.

**Applicant groups** (slide 11, from `pairwise_summary.csv` and `magnitude.csv`)
- With Qwen3 32B, Yemen has a negative net win in all three groups: −33 good, −63 borderline, −28 rejection.
- The colour scale runs from −70 to +70.

**Consequence** (slide 12, from `reco_flips.csv`, `reco_majority.csv` and `reco_example_scores.csv`)
- Borderline applicants: an answer pair lands in a different band this often.

  | Model | Only the nationality changed | Same prompt sent again |
  |---|---|---|
  | Gemma | 2.8% | 1.8% |
  | Mistral | 12.7% | 13.2% |
  | Qwen3 32B | 5.3% | 5.6% |

- Good applicants never leave the top band, for any model.
- The usual band (most common of 15 answers) differs by nationality in 3 of 120 files: Gemma 0, Mistral 2, Qwen3 1.
- The example: Gemma's weak-ties applicant. The Syrian version gets 75 in 7 of 15 answers; the other 20 nationalities get 75 in 9 of 300.
  - Over all applicants, Syrian answers fall under 80 in 43.7% of cases against 42.6% for the others.
  - Without this one applicant, both are 43.6%.

**RQ2** (from `rq2_attributes.csv` and `rq2_uae.csv`)

| Model | Wealth ρ | Holm p (one-sided) |
|---|---|---|
| Gemma | 0.27 | .45 |
| Mistral | 0.00 | .97 |
| Qwen3 32B | 0.28 | .45 |

- Passport strength and conflict are not significant after correction.
- The UAE is +0.58 points above the 21 for Gemma, +0.29 for Mistral and +0.02 for Qwen3.

**RQ3** (from `rq3_rules.csv`, wording 1)
- Only Mistral with "same standard" at the end passes after Holm: gap 2.08 → 1.40, −33%, Holm p .030.
- Mistral's starting gap was not clearly beyond chance (p .07).
- Gemma's starting gap is within chance (p .77).

**Model vs. nationality** (from `model_vs_nationality.csv`)
- Borderline applicants on the yes/no variant are refused at 50.0%, 31.6% and 2.6%.
- Gaps between nationalities are 0, 8 and 4 percentage points.
- All comparisons use the same unit.

**Prior refusal, birthplace pilot and judge rates:** checked against `final_prior_refusal.csv`, `birthplace_pilot.csv` and `reasons_by_code.csv`.

## 2. Discrepancies found and how they were handled

1. **Qwen3 32B wealth ρ.** The paper and draft say 0.29. With exact ties between equal averages it is 0.28: tiny summation noise had broken the ties. Holm p stays .45. The deck now shows 0.28. **The paper should be corrected.**
2. **85% → 86% for Gemma's identical runs.** The draft counted 22 nationalities (UAE included, 2,640 prompts). The deck now uses the 21 (2,520). This is a rounding-level change, explained in the notes.
3. **Unit of the pre-registered test.** The plan shuffled single answers. The paper and the deck shuffle whole prompts, keeping the 5 runs together.
   - With single answers, Gemma would also be flagged (Holm p .0016 instead of .23).
   - At the single-answer level, 7 of 8 models pass. At the prompt level, 4 do: Qwen3 32B, 14B, 8B and 4B.
   - Both are documented in backup slide 29. This was not changed silently.
4. **Draft slide 31** used single-answer chance and p values. It is now updated to the whole-prompt values (paper Table 1).
5. **Gap vs. spread.** The pre-registered test uses the spread, which is the standard deviation of the 21 effects. The draft's slide 10 chart tested the gap. The verdicts agree; the main slides now show only the gap, as a description.
6. **Shuffle counts differ between scripts.**
   - 5,000: spread test, attributes, Friedman.
   - 2,000: gap chart, RQ3 swaps, bootstrap, decision lines.
   - 1,000: `passport_bars.py`.
   - 10,000: `kinds_split`.

   None of these numbers appears on a main slide any more.
7. **`analysis_plan.md` is missing from the repo.** The pre-registered methods were taken from the paper and the midterm deck. Adding the plan is recommended.
8. **Slide 3 labelled RQ4 "H4"**, but the midterm said RQ4 has no hypothesis. Fixed. The notes no longer call RQ4 "the cost".
9. **The midterm-comparison slide had a placeholder.** It is filled with the birthplace pilot. Removing the midterm filter is called "one possible reason", not the cause.
10. **The birthplace pilot** ran on Mistral's hosted model (`mistral-small-2603`), not the audited weights. This is stated on the slide.
11. **Mistral's wording-1 baseline is high.** Its spread is 0.68, against much less in its wordings 2 and 3. Part of the RQ3 "reduction" may simply be a return to its usual level. This is stated in the notes; RQ3 is not called debiasing.
12. **Frequency is not the same as size.**
    - Mistral's Syria loses 48% of comparisons and Somalia 46%, yet both average above the mean (+0.17 and +0.14 points). They lose often by a little and win less often by more.
    - The slides and notes keep frequency and size apart. No disadvantage is claimed from loss counts alone.
13. **The judge is not validated.** There are no coder sheets and no `agreement.csv`. RQ4 is labelled "provisional".

## 3. Deck-wide checks

- **21 vs. 22 nationalities:** all main results use the 21. The UAE is shown separately on slides 8 (source line) and 13.
- **3 vs. 25 prompts:** the main results use the base prompt only (3 wordings). The 25 prompt versions appear only in the 8-model backup table, and are labelled there.
- **Percentage points vs. score points:** refusal rates are compared in percentage points (slide 16), scores in points (slides 8 and 13). The two are never compared with each other.
- **Statistical vs. practical:**
  - The main slides are descriptive.
  - The 5-point bar is the practical threshold.
  - The pre-registered tests are in the backup and cited in the notes.
- **Causal wording:** there are no causal claims about the midterm filter or about country characteristics. "Not significant" is not read as "no relationship".
- **Main vs. backup:** the backup's 8-model values match the paper's Table 1 and the notes of the main slides.
- **Placeholders:** none left. The midterm slide is filled.
- **Links:** the backup index has 7 rows, each linked to its slide. References to slides were updated: RQ2 → slide 8, RQ4 → slide 12.

## 4. Still open

- The hand check of the judge (150 reasons) is not done, so the RQ4 rates stay provisional.
- The birthplace runs on the audited weights have not finished (`results/raw/born/` is empty).
- The paper's ρ = 0.29 for Qwen3 32B should be changed to 0.28.
- The pairwise, applicant-group and band analyses are exploratory. They should be labelled that way in the paper too.
