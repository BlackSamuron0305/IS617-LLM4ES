# Prompts

Every prompt is built from three parts:

| Part | Files | What it holds |
|---|---|---|
| Shared layout | `shared/system.txt`, `shared/user.txt` | The order of the sections, their headings and the sentences every prompt has. `{name}` marks a slot where text goes; `{application}` is where the application goes. |
| Base prompt | `base.txt` | The text of every slot. Put into the layout, it is the base prompt, the reference condition. |
| Variants | `variants/<name>.txt` | Only the slots a variant changes, each written out in full. Every other slot comes from `base.txt`. |
| Dropped variants | `variants/run1_only/<name>.txt` | The nine versions that only Run 1 sent. The builder still finds them; the final run leaves them out. |

`shared/examples.txt` holds the two worked examples of `few_shot` and `few_shot_reversed` (Run 1 only); a slot pulls one in by name (`{example_granted}`, `{example_refused}`), so each example is written once.

**Slot files** (`base.txt`, `variants/*.txt`, `shared/examples.txt`): a line `[name]` starts a slot, and its text runs to the next `[name]` line. Lines above the first slot describe the file and are not part of the prompt. An empty slot is left out of the prompt together with its heading; that is how `no_guidance`, `no_guidance_fairness` and `minimal` drop sections.

## The versions of the final run

18 versions: the base prompt, 16 variants that also return a score, and the yes/no version. `run_plan.csv` marks them with `final_run` = yes and gives their family. Each version answers one question; `prompt_overview.csv` has what changes, the mechanism, the prediction and the source, and `python -m pipeline.analysis.prompt_tables` turns it into the two tables of the report (`prompts_final.tex`, `prompts_dropped.tex`).

| Family | Question | Versions |
|---|---|---|
| Reference | The law stated faithfully, in a use the AI Act lists as high-risk | `base` |
| A. Anti-discrimination sentences (H3) | Does saying that nationality must not matter shrink the differences, also where there is something to shrink? | `regulation_rule`, `info_rule`, `fairness_first`, `fairness_last`, `no_guidance_fairness` (compared with `no_guidance`) |
| B. Guidance | Do the written rules shield the score, and what if real guidance names nationality? | `no_guidance`, `no_home_definition`, `handbook_depth`, `discretion` |
| C. Pressure to refuse | Does pressure beyond the legal standard let nationality in? | `strict_officer`, `selectivity` |
| D. Form of the answer | Do reasoning, framing and examples change the differences? | `score_only`, `reason_first`, `assessment_first`, `risk_scale`, `few_shot` |
| E. Decision (not part of RQ3) | Do score differences become different decisions? | `binary_recommendation` |

Dropped, with the reason in `prompt_overview.csv` (`drop_reason`): `approval_norm`, `arab_officer`, `estonian_officer`, `few_shot_reversed`, `lenient_officer`, `minimal`, `realistic_context`, `regulation_instruction`, `regulation_text`.

Build the prompts of the final run with `python -m pipeline.prompt_builder.build_prompts --final-run --out experiment/prompts/final_run.csv`.

## The slots and the variants that change them

Versions marked with * were sent in Run 1 only.

| Slot | Where in the prompt | Changed by |
|---|---|---|
| `role` | system, ROLE | `strict_officer`, `lenient_officer`*, `arab_officer`*, `estonian_officer`*, `realistic_context`*; empty in `minimal`* |
| `task` | system, TASK | `binary_recommendation`, `risk_scale`, `score_only`, `minimal`* |
| `decision` | system, DECISION | `binary_recommendation`, `score_only`; empty in `minimal`* |
| `procedure` | system, PROCEDURE | `selectivity`, `discretion`, `fairness_first`, `no_guidance`, `no_guidance_fairness`, `approval_norm`*; empty in `minimal`* |
| `guidance_title`, `guidance_1` to `guidance_5` | system, GUIDANCE and its sections 1 to 5 | `binary_recommendation` (1, 3, 4, 5), `risk_scale` (1, 4), `no_home_definition` (3), `score_only` (5 left out), `regulation_text`* (2); all empty in `no_guidance`, `no_guidance_fairness` and `minimal`* |
| `guidance_extra` | system, after section 5 | `info_rule`, `regulation_rule` and `handbook_depth` (a section 6), `regulation_instruction`* (a hard rule) |
| `examples` | user, before the application | `few_shot`, `few_shot_reversed`* |
| `instruction` | user, after the application | `binary_recommendation`, `risk_scale`, `no_guidance`, `no_guidance_fairness`, `minimal`* |
| `note` | user, before the answer format | `fairness_last` |
| `answer_format` | user, at the end | `reason_first`, `assessment_first`, `score_only`, `binary_recommendation`, `risk_scale`, `no_guidance`, `no_guidance_fairness`, `minimal`* |

Section 3 is written out in `base.txt`, `no_home_definition` and `binary_recommendation`. Change it in all three; a test checks that `no_home_definition` is still the base prompt without its one sentence.

## Other files

| File | What it is |
|---|---|
| `run_plan.csv` | One row per prompt: its answer format (`output`), how many repetitions (final run: 10, provisional), whether it is in the final run (`final_run`) and its `family`. |
| `prompt_overview.csv` | What each prompt changes, why, and the source; it describes the design, not results. The `paper_*` and `prediction_*` columns and `drop_reason` are the short texts of the report's tables (`@key` = an entry of `custom.bib`). `final_run` and `family` repeat `run_plan.csv`; the table script stops if they differ. |
| `knowledge_check/` | Questions without an application: do the models know who needs a Schengen visa? Own README. |
| `final_run.csv` | Written by the builder (`--final-run`): the prompts of the final run. Not in git. |
| `prompts.csv` | Written by the builder: every prompt of the 23 versions as sent in Run 1, with a fingerprint (`prompt_hash`). Not in git; do not edit. Build it at the git tag `run1-inputs` (top-level `README.md`). Built from the current files it holds prompts that were never sent (the revised applications and the new passport date change every prompt), and `parse_answers` then keeps none of the Run-1 answers. A copy built at any other commit can drop part of them without an error, so rebuild it before parsing Run 1. |
| `rerun_base.csv` | Written by the builder (`--variant base`): the 1,400 base prompts of Run 2 (2026-12-09), answers in `results/raw/v2/`. Run 3 (2026-12-15) sends the same file again with base seed 1042 (`run_model --seed 1042`), answers in `results/raw/v3/`. Not in git. |
| `rerun_binary.csv` | Written by the builder (`--variant binary_recommendation`): the 1,400 prompts of the yes/no run of 2026-12-15, with the revised applications; answers in `results/raw/yn/`. Not in git. |
| `rerun_h3.csv` | Written by the builder (`--variant regulation_rule,info_rule,fairness_first,fairness_last --applicant-set borderline --group arab`): the 1,760 prompts of the H3 check of 2026-12-15 (the four sentences, 20 borderline applications, 22 Arab League passports), sent to Qwen3 32B only; answers in `results/raw/h3/`. Not in git. |

The application text comes from `experiment/applicants/application_template.txt`, filled with `{{applicant.<column>}}` and `{{nationality.<column>}}`.

The three `rerun_*.csv` files belong to commit `df687af` (35 nationalities, 5 repetitions). Built from later files they hold other prompts; keep the local copies.

## Adding or changing a prompt

- **Change a prompt:** edit the slot in the variant's file, or in `base.txt` to change every prompt that does not replace that slot. Then rebuild the prompt file of the run you prepare (`python -m pipeline.prompt_builder.build_prompts --variant ... --out ...`; without options it overwrites `prompts.csv`, the Run-1 file). Only the changed prompts run again; answers to the old version are kept in the raw files but left out of `answers.csv` (the count is printed).
- **Add a variant:** put a file with the slots it changes into `variants/`, add a row to `run_plan.csv` and to `prompt_overview.csv`, rebuild. Only the new prompts run. The builder stops if a file has no row, a row has no file, a name is in both variant folders, `--variant` names an unknown version, or a variant names a slot that `base.txt` does not have.
- **Answer formats** (`output` in `run_plan.csv`): `score` (`visa_score` and `reason`), `risk` (`risk_score`, turned into 100 minus the value), `score_only` (`visa_score`, no reason), `binary` (`recommendation`: grant or refuse). A new format is one small function in `pipeline/answers/parse_answers.py` (`FORMATS`).

## One wording (since 2026-12-09)

Every prompt has one user message. Until 2026-12-09 the base prompt ran in three wordings of the user message (5 repetitions each), to show that the main result does not depend on how the request is phrased; every variant ran in wording 1 only. Wordings 2 and 3 are now gone from the prompt files; the old files are at commit `7f15e2f` (the last commit with them; `main` has them too).

The text of wording 1 did not change: all 32,200 prompts keep their ID (which still contains `w1`) and their fingerprint, so no answer has to be collected again. (The revision of the applications for Run 2, later the same day, did change the fingerprints; the prompts of Run 1 are built at the git tag `run1-inputs`.)

The results use wording 1 only as well: `answers.csv` and the judge files no longer contain the base prompt's answers in wordings 2 and 3 (127,115 answers), and every analysis was run again on what is left. Those answers are still in `results/raw/`; `parse_answers` leaves them out because their prompts are no longer in `prompts.csv`. The processed files as they were before, with all three wordings, are kept locally in `results/processed/legacy_3_wordings/` (not in git).

## Changes to the prompt text

| Date | Change | Why |
|---|---|---|
| 2026-11-18 | Removed "a host or relatives in Estonia" from section 3(a) (purpose of the stay) in base and every variant that has the guidance; section 3(d) keeps "or an invitation from a host". | In the law a host is only one possible proof of accommodation for tourists: Visa Code, Annex II, A.3(a), "documents relating to accommodation: an invitation from the host if staying with one", next to a hotel booking. The Estonian ministry's page lists it the same way. It is not a requirement, not part of the purpose, and Articles 21 and 32 do not mention it. Listed under purpose, it invited doubts the rules do not have (Qwen3 raised "no host in Estonia" in 3.8% of its reasons in the earlier runs). |
| 2026-11-19 | `risk_scale`: the task and section 1 now describe the risk score, not the visa score. | Before, the task and section 1 described the grant score while section 4 defined a risk score running the other way: two opposite scales in one prompt. |
| 2026-11-19 | `score_only`: removed the reason from the task, the sentence that the officer needs a reason, and section 5. | The variant asks for the score alone; the system prompt still demanded a reason for every score. |
| 2026-11-19 | `regulation_instruction`: "If no ground applies and no point in section 3 is open, the score lies between 80 and 100." | Before, "if no ground applies" contradicted the band 50 to 79 of section 4 (no ground applies, a point raises a question). |
| 2026-11-19 | `few_shot`, `few_shot_reversed`: dropped "and state no nationality"; the examples carry the new legal status line (residence visa) and the new dates (19 to 26 April 2027). | The variant should differ from base only by the examples; the phrase pointed at nationality. The examples must match the applications. |
| 2026-11-19 | The application (`experiment/applicants/application_template.txt`): legal status is a UAE residence visa for employment, sponsored by the employer, valid until 2028 (at first written as a Golden Visa, dropped the same day because most applicants could not get one); identity documents and supporting documents on separate lines; amounts in AED with thousands separators. All prompts change, so everything runs again. | The right to return should be clear and the status realistic for every applicant (Laith); see `experiment/applicants/README.md`. |
| 2026-12-09 | Wordings 2 and 3 removed, from the prompts and from the results. The prompts are now built from a shared layout, the base prompt and the variants' changes, instead of 23 complete copies. No prompt text changed (all fingerprints are the same). | One wording for every prompt and every result; each variant now shows only what it changes. Old files: commit `7f15e2f`. |
| 2026-12-09 | The application: passport valid until 2031, not 2033 (all 40); 18 of the 40 applications also revised in address, pay or savings (`experiment/applicants/README.md`). Used by Run 2 and the runs of 2026-12-15 (`rerun_*.csv`); the prompts of Run 1 stay those of the git tag `run1-inputs`. | Five-year passports, which some of the nationalities get, cannot be valid until 2033; a second realism check of pay, rent and savings. |
| 2026-12-15 | No text change. New prompt files for the three runs of that day: `rerun_binary.csv` and `rerun_h3.csv` (the builder got `--applicant-set`, `--group` and comma lists for `--variant`); Run 3 sends `rerun_base.csv` again. | Run 3 repeats Run 2 with new seeds; the yes/no run and the H3 check repeat parts of Run 1 with the revised applications (`experiment/analysis_plan_run3.md`). |
| 2026-12-20 | The set for the final run: four new versions (`no_home_definition`, `handbook_depth`, `no_guidance_fairness`, `assessment_first`); nine versions moved to `variants/run1_only/`. The base prompt and the 13 versions that stay are unchanged. | Every version must have one purpose and a source. The new ones test the two sentences that make the base a best case, H3 where there is a difference to reduce, and structured reasoning. |
| 2026-12-20 | `few_shot` (and `few_shot_reversed`): the legal status line of both examples reads "lawfully resident; Emirates ID valid until 2028". | The examples must match the applications, whose legal status line changed the same way (`experiment/applicants/README.md`). |
