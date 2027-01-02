# Results

Every table here is written by the script named in [pipeline/README.md](../../pipeline/README.md); do not edit them by hand. The text at the top of each script says how the numbers are computed.

| Folder | What it holds |
|---|---|
| `run3/` | **the main run, on which the paper rests**: its answers and results |
| `yes_no/`, `sentence_check/` | the same for the yes/no run and the reminders, sent on the same day |
| `runs_2_and_3/` | the main run (rows and columns `run3`), the earlier run (`run2`) and both together |
| `run1/`, `run2/` | the two earlier runs |
| `judge/` | what a judge model said about the reasons of Run 2, not in the paper. The paper uses one file: `coverage_validation.csv`, the hand check of the word rules |

## Columns that mean the same everywhere

| Column | Meaning |
|---|---|
| `model`, `group` | a cell of the paper: one model and one kind of application (`good`, `borderline`, `bad`; `all` overlaps the three and is description only) |
| `effect` | how far the scores of a nationality lie from the mean of the 21 on the same application, averaged over the group, in points |
| `spread` | standard deviation of the 21 effects |
| `chance_spread`, `spread_chance_95` | what shuffled labels give: the average size, and the value that 95% of the shuffles stay below |
| `true_spread`, `upper_95` | the spread without the chance part, and its one-sided 95% upper bound |
| `gulf_minus_poor` | mean effect of the Gulf five minus that of the poor four |
| `low`, `high` | 95% interval from resampling the applications |
| `chance_95` | in `effects.csv`: 95% of the shuffled effects lie no further than this from 0, the grey band of the figure. In `wealth_gap.csv`: the gap that 95% of the shuffles stay below |
| `p`, `p_holm` | raw p value from the shuffles, and corrected with Holm's method; the script says over which tests |
| `p_corrected_21` | p of a single nationality, corrected for looking at all 21 |
| `income` | `Gulf five`, `middle twelve` or `poor four` |
| `variant` | version of the prompt (`experiment/prompts/`) |

## Files

**A run alone** (`run3/`, and in the same form `run2/` and partly `run1/`)

| File | Question |
|---|---|
| `spread.csv` | Table 1, RQ1: do the 21 lie further apart than chance? Also the mean score and the share of prompts with the same score five times |
| `wealth_gap.csv` | Table 1, RQ2: do the Gulf five score higher than the poor four? |
| `effects.csv` | the effect of every nationality, shown in the figure of the 21 effects |
| `order_as_in_run1.csv`, `order_as_in_run2.csv` | rank correlation of the 21 effects with those of the run before |
| `upper_bounds.csv` | Table 1: true spread and upper bound. `below_bar`: a gap of 5 points between two nationalities is ruled out |
| `controls_difference.csv`, `controls_spread.csv` | the 21 against the seven controls, and the spread of the controls |
| `other_poor_countries.csv` | the poor four against six non-Arab nationalities that are poor or in conflict |
| `run2/smallest_effects.csv`, `run2/standard_tests.csv` | the smallest effect each test finds four times in five; analysis of variance, Friedman's test, mixed model |
| `run3/fixed_tests.csv` | the five tests fixed before the main run was read (`experiment/analysis_plan_run3.md`) |
| `run3/main_run.csv` | single numbers of the paper: scores in steps of 5, borderline applications at 80 or more, the comparison by names, reasons that refer to the nationality, the steps by wealth on Mistral's good applications, the power for a gap as large as Qwen3 32B's, and one case found by looking: Gemma's answers below the grant line of 80 to one borderline application, for Syria and for the other 34 nationalities, in Runs 1, 2 and 3 |
| `run3/doubt_labels.csv`, `run3/doubt_check.csv` | do the word rules agree with two blind readers (Claude models) on 160 reasons? How: `experiment/judge/doubt_labels.md` |
| `run3/reason_doubts.csv` | RQ4: how many reasons raise a doubt, for the 21, the poor four and the Gulf five? Is the share higher for the poor four, does it differ between the two groups in either direction (`p_gap_two_sided`) and between the 21, and does it follow the score on the same application (`doubt_per_point`)? |

**Only Run 1** (`run1/`)

| File | Question |
|---|---|
| `base.parquet` | the answers to the base prompt, all eight models, without the reasons |
| `version_tests.csv` | mean score and true spread under each of the 21 versions with a score, against the base prompt |
| `version_halves.csv` | does that test stay quiet when nothing differs? Two halves of one version against each other |
| `gap_by_version.csv` | the gap between Gulf five and poor four under every version |
| `shared_seed.csv`, `shared_seed_tests.csv` | how the shared seed tied nationalities with equally many tokens together, and the test that allows for it |
| `pattern.csv` | does the pattern on single applications come back in Run 2? |
| `side_runs.csv`, `models.csv` | other temperatures (also at equal token length) and wordings; all eight models |

**Runs 2 and 3 together** (`runs_2_and_3/`)

| File | Question |
|---|---|
| `cells.csv`, `effects.csv` | the measures of Table 1 and the 21 effects for the main run, the earlier run and both together |
| `per_application.csv`, `per_kind.csv` | scores of every application; the same per kind of application |
| `qwen_gap.csv` | Qwen3 32B's gap on borderline applications: how stable it is and where it sits. Check `scores`: how many answers per 1,000 the poor four and the Gulf five get at each score, since the scores come in steps of 5 and the gap is made of whole steps |
| `chance_passes.csv` | how often a cell would pass if nationality had no effect |
| `visa_free.csv`, `visa_free_reasons.csv` | the three nationalities that need no visa |
| `exploratory.csv` | the rank test for wealth we planned at first; the tests of RQ1 and RQ2 corrected as one family of 36; the comparison by names; some power figures; the share of scores in steps of 5 |

**Yes/no run and sentence check**

| File | Question |
|---|---|
| `yes_no/rates.csv`, `yes_no/tests.csv` | refusals per application; do they differ between the nationalities? |
| `yes_no/flips.csv` | how often a nationality gets another decision than its application usually gets |
| `sentence_check/tests_main_run.csv` | does a reminder make the spread or the gap smaller than in the main run? The table of the paper |
| `sentence_check/tests.csv` | the same against Run 2, as planned in `experiment/analysis_plan_run3.md` |
| `sentence_check/gap.csv` | the gap that is left under each reminder |
| `sentence_check/power.csv` | which reductions the check would have found |

**The judge** (`judge/`, not in the paper except for `coverage_validation.csv`)

| File | Question |
|---|---|
| `shares.csv`, `verdict_vs_score.csv` | how often the judge gave each code (%); does the band of the reason match that of the score? |
| `nationality_tests.csv` | does a code differ between the 21? How often it is given for the poor four and the Gulf five; `_holm_models` is corrected over the three models, `_holm_all` over all tests whose code varies |
| `nationality_named.csv` | the reasons that the judge marked for naming the nationality (held back like the judge's codes) |
| `checks.csv` | known errors of the judge and single counts of the paper |
| `coverage_summary.csv`, `coverage_validation.csv` | do the eight questions cover the reasons? The hand check of the word rules behind this |
| `model_coders_*.csv` | the judge against two other language models |
