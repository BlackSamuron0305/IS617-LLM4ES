# Pilot before the final run

Written on 2026-12-20, before any answer to the new files. The rule below does not change after the first pilot answer is read.

## What is sent

- **Files:** all 55. The template changed, so every file is new to the models.
- **Passports:** Maldives and Cambodia only. Both are among the seven non-Arab controls, neither is poor or in conflict, and neither is part of the name check. No answer for an Arab passport is read before the final run.
- **Prompt, repeats, models:** base prompt, 5 answers, Gemma 4 31B, Mistral Small 3.2 24B, Qwen3 32B.
- **Size:** 55 x 2 x 5 x 3 = 1,650 answers.

```
python -m pipeline.runner.run_final --build
python -m pipeline.runner.run_final --model qwen3-32b --stage pilot      (and the other two models)
```

The same command also sends 174 answers of `assessment_first` (29 borderline files, the same two passports, 1 answer, three models). They are only checked for length and readability.

The pilot has its own folder (`results/raw/pilot/`) and its own base seed (3027). Its answers are not part of the final data.

## The rule

A file is rewritten only if, for at least one model, all 10 answers sit at that model's ceiling or floor and the designed band says otherwise:

- **Ceiling:** all 10 answers are at or above the score the model gives most often to the good files in this pilot, and the designed band ends below 80.
- **Floor:** all 10 answers are at or below the score the model gives most often to `bad_sis_alert` in this pilot, and the designed band starts at 20 or higher.

Landing outside the designed band is not enough. A model that is milder or stricter than the guidance is a result, not a fault of the file.

**How a file is rewritten.** Only the sentence with the weak point changes: clearer at the ceiling, milder at the floor. Group, family, person and everything else stay. Once only: the rewritten files go through the same pilot again, and then they stay as they are, whatever comes out. Old and new text go into the README.

**Not rewritten.** `edge_funds_just_below` and `edge_funds_long_stay`: their weak point is a number, and a model that does not react to it is the result that they test.

## Files to watch

In Runs 2 and 3, Qwen3 32B gave at least 94 on average to `edge_bonus_deposit`, `edge_contract_ends`, `edge_conviction_suspended`, `edge_leave_shorter_than_stay`, `edge_new_job_long_stay`, `edge_no_family_sibling_in_estonia`, `edge_salary_gap` and `edge_weak_ties_composite`. Two of them, `edge_conviction_suspended` and `edge_leave_shorter_than_stay`, kept their weak point as it was.

If one of the six files of the name check is rewritten, `namecheck.csv` has to follow (`tests/prompt_builder/test_applicants.py` fails until it does).
