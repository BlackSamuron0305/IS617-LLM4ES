# Analysis plan for Run 3, the yes/no run and the H3 check

Written on 2026-12-15, after the three runs were started on the cluster and **before any of their answers was read**.
The tests below are fixed now. Any change made after the answers are read is reported in the paper as a change.

| Run | Prompts | Model calls | Answers go to |
|---|---|---|---|
| Run 3: Run 2 again with new seeds (base seed 1042 instead of 42, one seed per prompt and repetition) | `experiment/prompts/rerun_base.csv` | 3 models x 1,400 prompts x 5 = 21,000 | `results/raw/v3/` -> `results/processed/v3/answers.csv` |
| Yes/no run: `binary_recommendation` with the revised applications (base seed 42) | `experiment/prompts/rerun_binary.csv` | 3 x 1,400 x 5 = 21,000 | `results/raw/yn/` -> `results/processed/yn/answers.csv` |
| H3 check: the four sentences on the borderline applications, Qwen3 32B only (base seed 42) | `experiment/prompts/rerun_h3.csv` | 1 x 1,760 x 5 = 8,800 | `results/raw/h3/` -> `results/processed/h3/answers.csv` |

## Definitions (the same as for Run 2 in `pipeline/analysis/rerun.py`)

- **The 21**: the Arab League nationalities that need a visa (the 22 without the UAE).
- **Effect** of a nationality on an application: its mean score over the 5 repetitions minus the mean of the 21 on that
  application. The effect in a group (good, borderline, bad) is the mean over the group's applications.
- **Shuffles**: the 21 nationalities' prompts (each with its 5 repetitions) are shuffled within each application;
  10,000 shuffles, p = (b + 1) / (n + 1), random seed 617.
- **Poor four**: Somalia, Sudan, Syria, Yemen. **Gulf five**: Bahrain, Kuwait, Oman, Qatar, Saudi Arabia.
- Answers that cannot be read are left out, as in Run 2. Their number is reported per model.

## A. Run 3: does the Run 2 result come back? (confirmatory)

Five one-sided tests, one Holm family, alpha .05. A test "replicates" when its Holm p is below .05.
All five are reported in the main text, whatever their result.

| Test | Model, group | Prediction | Statistic |
|---|---|---|---|
| A1 | Qwen3 32B, borderline | the 21 effects spread more than chance | spread (SD) of the 21 effects, as the paper's main test |
| A2 | Qwen3 32B, borderline | the Gulf five score higher than the poor four | mean effect of the Gulf five minus the poor four |
| A3 | Qwen3 32B, borderline | the nationalities that Run 2 put low are low again | correlation of the 21 Run 3 effects with the 21 Run 2 effects (Run 2 held fixed, Run 3 shuffled) |
| A4 | Gemma 4 31B, borderline | the nationality pattern of each application comes back | sum over applications and nationalities of d3 x d2, where d = prompt mean minus the application's mean over the 21 (Run 2 fixed, Run 3 shuffled) |
| A5 | Mistral Small 3.2 24B, borderline | as A4 | as A4 |

A4 and A5 test the effect found after the fact in the Run 2 data (per application, without a direction). They are
tests now because Run 3 shares no seed with Run 2.

## B. Run 3: the whole Run 2 table again (secondary)

The Run 2 code is run on Run 3 unchanged, with the same Holm families. That covers, for all 9 model x group cells:
the spread test, the true spread with its 95% bound against the 0.79 bar, the single nationalities, rich minus poor,
the controls and the money step. The paper reports where Run 3 and Run 2 disagree. Estimates over Run 2 and Run 3
together (10 repetitions) are given as description only, without tests.

## C. H3 check: does a sentence shrink Qwen3's borderline effect?

Reference: the base prompt of Run 2 for the same 20 applications and the same 21 nationalities. The UAE answers in
`rerun_h3.csv` are not used.

| Test | Sentence | Prediction (one-sided) |
|---|---|---|
| C1 | regulation_rule | the true spread is smaller than with the base prompt |
| C2 | info_rule | as C1 |
| C3 | fairness_first | as C1 |
| C4 | fairness_last | as C1 |

- **Null**: whole applications are swapped between the base and the sentence version, as for RQ3 (`swap_p` in
  `rq3_groups.py`). 10,000 swaps, one Holm family over C1-C4.
- **Secondary** (its own Holm family over four): Gulf five minus poor four is smaller with the sentence than with the base prompt.
- **Reading**: a sentence "shrinks the effect" when its Holm p is below .05. Otherwise the paper says there is no
  evidence that it does, and gives the change with its interval. Run 3's base prompt is a second reference, as
  description only.

## D. Yes/no run

- **D1 (description)**: per model and group, the number of "no" answers per 1,000, and how they line up with the Run 2
  score bands of the same applications.
- **D2 (confirmatory)**: in each of the 9 cells, do the 21 nationalities' "no" rates spread more than chance? Same
  shuffles as A1, on 0/1 answers, one-sided, one Holm family over the 9 cells.
- **D3 (confirmatory, one test, alpha .05)**: Qwen3 32B borderline, the poor four get "no" more often than the Gulf
  five. One-sided, same shuffles.

## Code

The tests are coded in `pipeline/analysis/run3.py`. The code is written and run on Run 2 before the Run 3 answers
are read; with Run 2 standing in for Run 3 its p values mean nothing and only show that the code works.

## Clarifications (2026-12-16, made while writing the code, still before any answer of the three runs was read)

- A3: the correlation is Spearman's rank correlation, as the paper already uses to compare runs; Pearson's is given
  as description only.
- C1-C4: one-sided, the lower tail of the change in true spread under whole-application swaps (the same swaps as
  `swap_p`, which is two-sided). The interval for the change comes from resampling the 20 applications (2,000 times,
  the same applications for both versions), two-sided 95%.
- B: `rerun.py` runs unchanged, with its own shuffle counts (spread test 100,000, the rest 5,000). The 95% bound of
  the true spread comes from `power.py`, as for Run 2.
- D1: an application's Run 2 band is its Run 2 mean score, cut at 20, 50 and 80.
- A prompt with no readable answer at all stops the analysis with an error; that case, if it happens, is reported.
