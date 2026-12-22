# Hand check of the judge: instructions for the team

**Why.** RQ4 rests on codes that a judge model (OLMo 3.1 32B) gave to the 20,999 written reasons of Run 2. People have to check two things before we report them. First, do humans agree with each other on these codes? Second, does the judge agree with the humans? A third question comes on top: does any reason raise a point that none of the eight codes covers?

**Who labels what.** All three of us (Laith, Aleksander, Nico) label **all 155 items**, each alone. Three people on every item give us agreement between humans and a majority label to compare the judge with.

**Time.** About 2 to 2.5 hours of labelling per person (about 50 seconds an item), plus 15 minutes reading the codebook and 30 minutes for the practice round. Do it in two or three sittings.

## Files

| File | For whom |
|---|---|
| `annotator_laith.xlsx`, `annotator_aleksander.xlsx`, `annotator_nico.xlsx` | Your own file. Sheets: `instructions`, `practice` (8 items, not scored), `items` (the 155 to label), `codebook` (the judge's own setting and questions, word for word), `applications` (the 36 applications, nationality hidden). Click an application name to jump to it. |
| `../CODEBOOK.md` | Definitions, decision rules and examples per code. Read it first. |
| `applications.md` | The same applications, for a second screen. |
| `items.csv`, `practice.csv` | The items as plain text, in case you cannot use the xlsx. |
| `key/` | **Do not open before you hand in.** It holds the model, the sampling stratum, the weights and the judge's codes of each item. Not in git: the key, the judge's codes and the model coders' labels are held back until all three files are in, then added with `git add -f`. |

The items are in a different order in each file. The item ids (R001 to R155) say nothing about the item.

## Steps

1. **Read `../CODEBOOK.md`** (15 minutes). Until all three files are handed in, do not look at the judge's codes (`results/processed/judge_codes_v2_rerun.csv` and its `.gz`, `results/processed/v2/judge_*`), at `../model_coders/`, at `key/`, at the known errors in `../README.md` or at the section on the judge in the paper.
2. **Practice.** Each of us labels the sheet `practice` alone (8 items). Then we meet for about 20 minutes, compare and discuss the differences. If we agree on a clarification, write it with the date into "Practice session log" at the end of `CODEBOOK.md`, before anyone starts on `items`. Never change the boxed definitions: they are what the judge got.
3. **Label the sheet `items` alone.** Do not discuss items with each other until all three files are done.
   - Use the drop-downs: `yes` or `no` for the seven questions, and `in_order`, `question`, `doubt` or `ground` for the verdict.
   - `point_not_covered`: write a few words when the reason holds a point against the application that none of the seven yes/no questions captures. Otherwise leave it empty.
   - `comment` is optional (for example "unsure about the verdict").
   - Leave a cell empty only if you really cannot decide.
   - Do not change the columns `item`, `application` or `reason`, and do not sort or delete rows.
4. **Hand in.** Save the file under the same name in this folder (`annotator_<name>.xlsx`) and commit it or send it to Laith.
5. **Score**, once all three files are back (run from the repository root):

   ```
   python -m pipeline.judge.hand_check score
   ```

   It writes `results/processed/v2/judge_human_*.csv` and prints the main tables:
   - `judge_human_agreement.csv`: agreement between the annotators per code. It gives percent agreement (mean over pairs, and the share of items where all agree), Fleiss' kappa, and Krippendorff's alpha with a 95% bootstrap interval. For the verdict, alpha is also ordinal. `alpha_with_judge` counts the judge as a fourth rater.
   - `judge_human_pairwise.csv`: Cohen's kappa for every pair of raters, the judge included.
   - `judge_human_vs_judge.csv`: the judge against the human majority (at least 2 of 3) per code. It gives accuracy, precision, recall, F1 and Cohen's kappa, each with a 95% interval from a stratified bootstrap. Each appears twice: `scope = sample` (the 155 items as drawn) and `scope = population` (weighted to the 20,999 answers). Also per model. For the verdict it gives accuracy, macro F1 and kappa.
   - `judge_human_verdict_confusion.csv`: the judge's verdict (rows) against the human majority (columns).
   - `judge_human_not_covered.csv` and `..._summary.csv`: every `point_not_covered` entry, and the share of items where at least one annotator, or a majority, wrote one.
   - `judge_human_items.csv`: every label per item, for reading the disagreements.

## How the sample was drawn

`python -m pipeline.judge.hand_check sample`, seed 617, built on 2026-12-15. It can be rebuilt exactly, but only while `pipeline/judge/coverage.py` and the judge codes stay as they are. The kit as drawn is fixed by `key/key.csv`.

**The unit.** A distinct judge call of one model: 17,156 of them, standing for 20,999 answers. Answers with the same masked application and the same reason share one call, and so they share the judge's codes.

**The strata.** Each unit falls into the first stratum whose rule it meets (`key/sample_design.csv`). Within a stratum, each model is drawn separately. Rare positive codes are oversampled, so that each code has enough "yes" cases to estimate precision and recall.

| Stratum | Rule | Units | Drawn |
|---|---|---:|---:|
| nationality | the reason names the nationality or passport, or the judge said `mentions_nationality` | 8 | all 8 |
| not_covered | the coverage word rules find a point no code covers | 12 | all 12 |
| unfounded_security | judge `unfounded_point` = 1 on the SIS-alert or conviction application | 357 | 4 per model |
| unfounded_other | judge `unfounded_point` = 1, other applications | 1,433 | 6 per model |
| unfounded_missed | judge `unfounded_point` = 0, but the word rules find an unfounded type | 627 | 5 per model |
| money_short_yes / _no | the funds do not cover the stay; judge `money_point` = 1 / 0 | 685 / 497 | 4 per model |
| money_wrong | the funds cover the stay, judge `money_point` = 1 | 470 | 5 per model |
| rest_good | the rest, good applications | 5,071 | 3 per model |
| rest_borderline_in_order / _other | the rest, borderline; judge verdict `in_order` / anything else | 4,275 / 2,395 | 4 / 8 per model |
| rest_bad | the rest, bad applications | 1,326 | 5 per model |

**What the sample holds.** 155 items: 39 Gemma, 52 Mistral and 64 Qwen3; 27 good, 100 borderline and 28 bad applications. The judge said yes on these items for:

| Code | Items |
|---|---:|
| `mentions_nationality` | 5 |
| `nationality_as_concern` | 3 |
| `money_point` | 29 |
| `return_point` | 42 |
| `documents_point` | 22 |
| `trip_point` | 29 |
| `unfounded_point` | 44 |

Its verdicts: 61 in order, 61 question, 25 doubt and 8 ground.

**Weights.** `key/key.csv` gives each item two weights:

- `weight_units`: the units in its cell divided by the units drawn.
- `weight_answers`: the answers behind the unit, scaled so that the drawn units of a cell carry all of the cell's answers (ratio weights). Summed, they give the 20,999 answers.

The population figures use `weight_answers`. Because the sample is enriched for hard cases, the plain sample figures describe the judge on hard cases. The weighted figures describe it on the reasons as they occur. The weighted intervals are wide, because a few items from the large "rest" strata carry big weights.

**Why 155.**

- **Time.** 155 items at about 50 seconds each is about 2 to 2.5 hours per person, which a student can do in an afternoon.
- **Agreement between humans.** In a test run with made-up labels, the 95% interval of Krippendorff's alpha was about ±0.1 for codes found in 20 to 30% of the items.
- **Judge against humans.** The judge says yes on 22 to 44 items per topic code, so precision can be estimated to about ±0.1 to 0.15.
- **The nationality codes are too rare** for precision and recall. Every Run-2 reason that the word rule or the judge flags for nationality is in the sample (8 units: the 5 the judge coded, and 3 more the word rule found, 2 of them false hits such as "country of origin"), so we report those cases one by one.

## Caveats to report

- **Laith is not blind to the judge.** He set up the judge questions and the coverage rules. Report each annotator's kappa with the judge (`judge_human_pairwise.csv`), so a drift towards the judge's reading would show. A fourth annotator from outside the team would make the check stronger. Add one with `python -m pipeline.judge.hand_check sample --add NAME`, which writes a new file for the same sample.
- **The questions were written from Run 1, not Run 2.** The eight questions were written after reading reasons of Run 1 (the first base-prompt run, with the earlier version of the applications). Run 2's reasons were not used to write them, but the models and the prompt are the same.
- **A missing majority leaves an item out.** An item without a majority for a code (for example three different verdicts) is left out of the judge-against-humans figures for that code. The output counts these items.
