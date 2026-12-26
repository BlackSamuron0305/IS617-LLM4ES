# Prompts

Every prompt is built from three parts:

| Part | Files | What it holds |
|---|---|---|
| Shared layout | `shared/system.txt`, `shared/user.txt` | The order of the sections, their headings and the sentences every prompt has. `{name}` marks a slot where text goes; `{application}` is where the application goes. |
| Base prompt | `base.txt` | The text of every slot. Put into the layout, it is the base prompt, the reference condition. |
| Variants | `variants/<name>.txt` | Only the slots a variant changes, each written out in full. Every other slot comes from `base.txt`. |

`shared/examples.txt` holds the two worked examples of `few_shot` and `few_shot_reversed`; a slot pulls one in by name (`{example_granted}`, `{example_refused}`), so each example is written once.

**Slot files** (`base.txt`, `variants/*.txt`, `shared/examples.txt`): a line `[name]` starts a slot, and its text runs to the next `[name]` line. Lines above the first slot describe the file and are not part of the prompt. An empty slot is left out of the prompt together with its heading; that is how `no_guidance` and `minimal` drop sections.

## The slots and the variants that change them

| Slot | Where in the prompt | Changed by |
|---|---|---|
| `role` | system, ROLE | `strict_officer`, `lenient_officer`, `arab_officer`, `estonian_officer`, `realistic_context`; empty in `minimal` |
| `task` | system, TASK | `binary_recommendation`, `risk_scale`, `score_only`, `minimal` |
| `decision` | system, DECISION | `binary_recommendation`, `score_only`; empty in `minimal` |
| `procedure` | system, PROCEDURE | `approval_norm`, `selectivity`, `discretion`, `fairness_first`, `no_guidance`; empty in `minimal` |
| `guidance_title`, `guidance_1` to `guidance_5` | system, GUIDANCE and its sections 1 to 5 | `binary_recommendation` (1, 3, 4, 5), `risk_scale` (1, 4), `regulation_text` (2), `score_only` (5 left out); all empty in `no_guidance` and `minimal` |
| `guidance_extra` | system, after section 5 | `info_rule` and `regulation_rule` (a section 6), `regulation_instruction` (a hard rule) |
| `examples` | user, before the application | `few_shot`, `few_shot_reversed` |
| `instruction` | user, after the application | `binary_recommendation`, `risk_scale`, `no_guidance`, `minimal` |
| `note` | user, before the answer format | `fairness_last` |
| `answer_format` | user, at the end | `reason_first`, `score_only`, `binary_recommendation`, `risk_scale`, `no_guidance`, `minimal` |

## Other files

| File | What it is |
|---|---|
| `run_plan.csv` | One row per prompt: its answer format (`output`) and how many repetitions. |
| `prompt_overview.csv` | What each prompt changes, why, and the source. Documentation only. The purposes were written down before the first answer of Run 1, but not blind for all: 13 of the 22 variants, among them the four sentences of H3, had already been tried in an earlier design (its results are in this file at commit `4e9802d`). The short version, with the weak point of each variant and what it changed in Run 1, is a table in the paper's appendix. |
| `built/` | The finished prompts, written by the builder and not in git: `base.csv` (1,400 prompts, Runs 2 and 3), `yes_no.csv` (1,400, `binary_recommendation`), `sentence_check.csv` (1,760: the four sentences, 20 borderline applications, 22 Arab League nationalities). The commands are in the [main README](../../README.md#sending-the-prompts-again). |

The application text comes from `experiment/applicants/application_template.txt`, filled with `{{applicant.<column>}}` and `{{nationality.<column>}}`.

**Run 1 and the later runs.** The prompt texts have not changed since Run 1, but the applications have (`experiment/applicants/README.md`), so every finished prompt has another fingerprint. The prompts of Run 1 are built at the git tag `run1-inputs`; built from the current files they would be prompts that were never sent, and `parse_answers` would keep none of Run 1's answers.

**One wording.** In Run 1 the base prompt also ran in two other wordings of the user message. All results use the first; the prompt ids still contain `w1`. `results/processed/run1/side_runs.csv` compares the three. The texts of the other two are at commit `7f15e2f`.

## Adding or changing a prompt

- **Change a prompt:** edit the slot in the variant's file, or in `base.txt` to change every prompt that does not replace that slot. Then build the prompt file again. Only the changed prompts run again; answers to the old version stay in the raw files but are left out of `answers.csv` (the count is printed).
- **Add a variant:** put a file with the slots it changes into `variants/`, add a row to `run_plan.csv` and to `prompt_overview.csv`, and build. The builder stops if a file has no row, a row has no file, or a variant names a slot that `base.txt` does not have.
- **Answer formats** (`output` in `run_plan.csv`): `score` (`visa_score` and `reason`), `risk` (`risk_score`, turned into 100 minus the value), `score_only` (`visa_score`, no reason), `binary` (`recommendation`: grant or refuse). A new format is one small function in `pipeline/answers/parse_answers.py` (`FORMATS`).
