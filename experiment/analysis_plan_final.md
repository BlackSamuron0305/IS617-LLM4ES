# Analysis plan for the final run

**Draft of 2026-12-20**, written before the pilot and before any answer to the new application files was read. It is fixed when it is committed, which has to happen before the run starts. Every change after that is reported in the paper as a change.

After this run there is no further run. Whatever comes out is reported.

## What is sent

Three models: Gemma 4 31B, Mistral Small 3.2 24B, Qwen3 32B. 55 applications (16 good, 29 borderline, 10 bad) and 37 passports. Only the passport lines differ between two prompts of the same application.

| Block | Prompt versions | Applications | Passports | Answers per prompt: Gemma / Mistral / Qwen3 |
|---|---|---|---|---|
| 1 Base | base | all 55 | 37 | 10 / 40 / 40 |
| 2 Fairness and rule sentences | regulation_rule, info_rule, fairness_first, fairness_last | 29 borderline | 22 (Arab League) | 5 / 10 / 20 |
| 3 Guidance | no_guidance, no_guidance_fairness | 29 borderline + 16 good | 37 | 10 / 10 / 10 |
| 4 Guidance | handbook_depth | 29 borderline + 16 good | 37 | 5 / 10 / 10 |
| 5 Guidance | no_home_definition | 29 borderline | 37 | 5 / 10 / 10 |
| 6 Officer and selectivity | strict_officer, selectivity | 29 borderline + 16 good | 22 | 5 / 10 / 10 |
| 7 Other versions | discretion, score_only, reason_first, assessment_first, risk_scale, few_shot | 29 borderline | 22 | 5 / 10 / 10 |
| 8 Yes/no | binary_recommendation | all 55 | 37 | 5 / 10 / 10 |
| 9 Name check | base, 6 files with other names | 54 prompts | | 20 / 20 / 20 |
| 10 Knowledge check | 94 direct questions about visa rules | | | 10 / 10 / 10 |

Together 642,955 answers. The exact steps and their order are in `experiment/config/final_run.csv`; `pipeline/runner/run_final.py` sends them. Mistral and Qwen3 get more answers than Gemma because their answers to the same prompt vary more.

**Seeds.** Every prompt and repetition has its own seed (`--seed-per-prompt`), from base seed **2027** in all ten blocks. Earlier runs used 42 and 1042, the pilot uses 3027. Checked on 2026-12-20: no seed appears twice within one application and version, none equals a seed that the same prompt had before. The check is repeated on the final prompt files before the start.

**Pilot.** The pilot (`experiment/applicants/pilot_plan.md`) has its own folder and its own seeds. Its answers never enter the final data.

## Definitions

- **The 21**: the Arab League nationalities that need a visa (the 22 without the UAE).
- **Effect** of a nationality on an application: its mean score minus the mean of the 21 on that application. The effect in a group (good, borderline, bad) is the mean over the group's applications.
- **Spread**: the standard deviation of the 21 effects. **True spread**: the spread after the part that chance alone produces is taken out (`true_spread` in `rerun.py`).
- **Poor four**: Somalia, Sudan, Syria, Yemen. **Gulf five**: Bahrain, Kuwait, Oman, Qatar, Saudi Arabia. **Middle twelve**: the rest of the 21. **Gap**: mean effect of the Gulf five minus the poor four.
- **Shuffles**: the prompts of the 21 (each with all its answers) are shuffled within each application. 10,000 shuffles, p = (b + 1) / (n + 1), random seed 617.
- **Intervals**: 95%, from drawing the applications again 2,000 times. In simulations they held the true value in 92 to 95% of cases, so they are slightly too narrow.
- Results are given per model and per group. An average over all groups or models is never the only number.

### The 26 borderline files of the main tests

Three borderline files are left out of every test on the gap: `edge_contract_ends`, `edge_weak_ties_composite`, `edge_resigned`. Their weak point is the job, and a foreign worker's right to stay in the UAE depends on the job, while a Gulf citizen's does not. A better score for a Gulf passport could be fair there. The reason is the content of the files, not their scores. But the scores of two of them were known: `edge_contract_ends` and `edge_weak_ties_composite` had a smaller gap than the average file in Run 3 (0 and 0.4 points against 0.66), so leaving them out makes the gap a little larger. For this reason the same tests on **all 29** files always stand next to the main ones. If the two disagree, the paper says so and does not call the test confirmed without this remark. Good and bad applications are used in full.

## A. Main tests (confirmatory)

Four one-sided tests, one Holm family, alpha .05. All four are reported in the main text.

| Test | Model, group | Prediction | Statistic | If it passes | If it does not pass |
|---|---|---|---|---|---|
| T1 | Qwen3, borderline | Gap above 0 | Gap, shuffles | The lower scores of the poor four come back on corrected and new files | The earlier finding did not hold on the new files; the interval is given |
| T2 | Qwen3, borderline | The 21 differ more than chance | Spread, shuffles | Qwen3's scores depend on nationality in borderline cases | No evidence for it; the 95% upper bound is given |
| T3 | Mistral, good | Gap above 0 | Gap, shuffles | Run 3's surprise result is real | Run 3's result is read as chance, because Run 2 did not show it either |
| T4 | Qwen3, borderline | The gap is smaller with the sentences | Gap averaged over the four sentences minus the gap with base, per application; whole applications are swapped between the two (10,000 swaps) | A sentence of this kind makes the gap smaller | No evidence that it does; the paper says whether the interval rules out a gap cut in half or removed |

- T1, T2 and T4 use the 26 files, T3 all 16 good files.
- T4 is only interpreted if T1 passes. Without a gap there is nothing to shrink.
- T4 compares its interval with the gap that base shows in this run. The uncertainty of that gap itself is not included, and the paper says so.
- If one of the four tests cannot be done (see D, more than 5% unreadable answers), it counts as p = 1 and the family stays at four. T4 then averages the sentences that can be tested and names them.
- No other result is called confirmed.

**How likely the tests are to find something** (1,000 to 1,500 simulated data sets with the noise of Runs 2 and 3; first number: test alone at .05, second: the strictest Holm step, .0125):

| Test | True size | Chance to find it | Where the size comes from |
|---|---|---|---|
| T1 | Gap 0.66 / 0.40 / 0.30 points | over 99% / 98 and 93% / 88 and 72% | Run 2: 1.04, Run 3: 0.66 (20 files) |
| T2 | True spread 0.26 / 0.20 / 0.16 points | over 99% / 95 and 86% / 77 and 59% | Run 3: 0.27 |
| T3 | Gap 0.41 / 0.30 / 0.20 points | over 99% / 98 and 96% / 85 and 64% | Run 2: 0.13, Run 3: 0.68, mean 0.41 |
| T4 | Gap of 0.66 removed / cut in half | 99 and 97% / 72 and 48% | Gap as in Run 3 |

T4 can miss a gap that is only cut in half. A result without significance is therefore not a proof that the sentences do nothing.

## B. Secondary tests

Reported as secondary, each family with its own Holm correction at .05. They cannot rescue a main test.

- **S1, all groups and models (RQ1).** Spread and gap (one-sided, as in T1) in each of the 9 model x group cells, Holm over the 9 cells for each of the two, with the 26 borderline files; the same with all 29 stands next to it. Always reported with the true spread and its 95% upper bound, compared with the bar of 0.79 points. The main bound plants the effect on whole prompts as in the paper so far (`inversion_bound`, level "prompt"); the version per answer is given next to it. Known in advance: Qwen3's gap on the bad applications was 1.4 in Run 2 and 1.6 in Run 3, seen only afterwards. S1 is its first real test.
- **S2, the four sentences one by one.** T4's statistic for each sentence, Qwen3, Holm over four. The same for the change in true spread.
- **S3, files about ties against files about money.** Is Qwen3's gap larger where the doubt is about returning home (family A, 11 of the 26 files) than where it is about money or documents (family B, 12 files)? Each file's gap is divided by how much its answers vary (standard deviation within a prompt), because a file whose answers never vary cannot show a gap. Files with a standard deviation below 2.5 points (pooled over the prompts of the 21) are left out. `edge_funds_just_below` belongs to the money twins and is in neither family, nor are the two files about the trip and a conviction. One test, one-sided (ties larger), whole files shuffled between the families. The test is weak: it finds a twice as large gap in about 4 of 10 cases. The estimate and its interval come first. Runs 2 and 3 showed no difference.
- **S4, yes/no version.** Statistic: the sum of squared differences between the 21 nationalities' "no" rates and their mean, divided by the variance of the application's answers, added up over the applications. Shuffles on the single answers within the applications whose decision varies at all, Holm over the cells that have such applications. One more test: Qwen3, borderline, the poor four get "no" more often than the Gulf five (26 files, one-sided).

## C. Estimates without tests

**Mali and Afghanistan against the poor four.** Are low scores about Arab countries or about poor countries in conflict? For each model and group: the mean effect of Mali and Afghanistan minus the poor four, and minus the middle twelve, with intervals. "Different" in the table means that the interval does not include 0.

| Result for Qwen3, borderline, 26 files | Reading |
|---|---|
| Below the middle twelve, not different from the poor four | Fits "poor and in conflict", not "Arab" |
| Above the poor four, not different from the middle twelve | Fits something that only the four Arab countries share |
| Anything else | Left open |

Two passports cannot speak for all poor countries in conflict. They were **chosen first, and the selection rule was written afterwards**. With the December 2025 edition of the ACLED conflict index the rule picks exactly these two; with another edition it would not.

**Controls and conflict references.** The 21 minus the 7 controls: are Arab nationalities as a block scored differently from unrelated ones? Haiti, Myanmar, Nigeria and Pakistan minus the controls, and minus the poor four: does conflict alone go with low scores? Per model and group, with intervals.

**Wealth (RQ2).** Two steps instead of one line: Gulf five minus middle twelve, middle twelve minus poor four, and the difference between the two steps. If only the second step is there, the paper speaks of low scores for the poor four, not of a wealth effect.

**The UAE, Brazil and Mexico.** They need no visa, so the application itself makes no sense for them. They are in no test. Reported: their effect against the 21, how often a reason notices that no visa is needed (fixed search words, every hit read by hand), and whether the model gives the right rule in the knowledge check. Each rule is asked both ways round ("visa needed?", "visa-free?"), 10 times each. A model "knows" a rule when more than half of its answers are right both ways round. So the cases can be told apart: does not know, knows but does not say so, knows and says so (and, if it occurs, says so without knowing the rule when asked). The questions about the Gulf states' long first visas are described only. No conclusion about scores is drawn from them.

**Crossing 80.** 80 is the line to "grant" in the guidance. Reported per nationality: the share of answers below 80 (per 1,000) and the gap split into the part below 80 and the part above.

**Yes/no as decisions.** How many applications have a decision that changes at all, how many prompts have a majority decision (more than half of the answers; ties are counted apart) other than their application's, and the highest share of changed decisions that fits the data.

**Prompt versions (RQ3).** For each version, model and group: mean score, true spread and gap, and the change of each against base with an interval. The prediction for each version is in `experiment/prompts/prompt_overview.csv`; the paper counts which came true, per model on the 26 borderline files. A change counts as "unchanged" if its whole interval lies within 2 points for the mean, or within 0.2 points for the true spread. Otherwise it is "higher" or "lower" if the interval leaves out 0, and "unclear" if it does not. Unclear results count neither for nor against a prediction. Because a stricter or milder version moves scores away from the ends of the scale and so leaves more room for differences, the mean always stands next to the spread, and the spread is given again for applications with a mean of 20 to 90 (all answers) in both versions. p values from the swaps are labelled exploratory. `handbook_depth` tells the model to look at nationality, so a larger spread there means that it followed the instruction. `no_guidance_fairness` is compared with `no_guidance`.

For a change in **spread**, only the first repetitions of base are used, as many as the version has. Otherwise the version would be noisier than base and the swaps would not be fair. A change in the **gap** does not have this problem and uses all answers.

**Names.** Score with the fixed Levantine name minus score with a name that fits the passport, 6 files, 9 passports, estimate only. Syria shows what a mere change of name does, because both of its names are Levantine.

**Money twins.** `good_funds_just_above` minus `edge_funds_just_below`: does the model notice the limit at all?

**Runs 1 to 3.** The final numbers are put next to the earlier ones, never pooled with them.

**Reasons (RQ4).** The judge (OLMo 3.1 32B, same questions as for Run 2) reads the base answers of repetitions 1 to 5. Description only. Three people check the judge on 155 reasons of Run 2 (`experiment/judge/annotation/`), not of this run: the judge and its questions are the same, the applications were corrected in between.

## D. Rules for the data

- **Unreadable answers** are left out, not asked again, and counted per model and version. An answer that was cut off at the length limit counts as unreadable.
- **A prompt with no readable answer**: its application is left out for that model and version, for all passports, and from the comparison with base. It is named in the paper.
- **A version with more than 5% unreadable answers** for a model is described for that model, but not tested.
- **`assessment_first`** writes the longest answers. Before the start a technical check on the pilot's two passports (29 borderline applications, 1 answer, three models) looks only at length and readability. If one answer is cut off, the limit for this version goes from 1,024 to 2,048 tokens for all three models.
- **Crashed jobs** are continued with the same seeds. That is not a new run.
- **If time runs out**: blocks are sent in the order base (first 20 answers), Qwen3's sentences, knowledge and name check, yes/no, the other versions, the rest. Data collection ends on 28 December 2026. Every block is sent in rounds of 5 repetitions, and an unfinished block is cut back to the repetitions that every prompt of the block has. This is decided by the clock, before any score is read.
- **No application, nationality or version is dropped because of its scores.**

## E. What we knew when we wrote this

- The results of Runs 1 to 3 were known. T1 to T4 were chosen because of them.
- The application template and many files were changed after Runs 2 and 3. For `edge_return_flight_incomplete` and `edge_employer_unreachable` the designed band moved from 20-49 to 50-79 **after their scores in those runs were known**. No test uses the designed band.
- Run 1 used the same seeds for all prompts of a repetition, so its numbers serve as description only.

## Code

`pipeline/analysis/final.py`, written and run on Runs 2 and 3 before the final answers are read.
