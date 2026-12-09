# Final presentation

**9-10.12.2026.** 12 minutes for each team + 15 minutes of Q&A. 25 points.

Criteria, copied from the course
[grading rubric](https://github.com/dess-mannheim/LLM4ESS/blob/main/grading_rubric.md)
(read 2026-10-04):

- [ ] Brief research question and motivation [1]
- [ ] Data and methods [2]
- [ ] Results [5]
- [ ] Conclusion and critique [2]
- [ ] Q&A [15]

Not every member has to present, but all members should be prepared to answer questions.
Keep to the allocated time.

The slides (PowerPoint) go in this folder.

## The deck

`final.pptx` is built by `build_final.py` (run from the repo root: `python report/3_final_presentation/build_final.py`).
Template and design: the pitch (`report/1_first_presentation/pitch.pptx`), as for the midterm. Wording drafted by
Claude Code at Laith's request (2026-11-19): rewrite it or declare it. Facts and sources are in the speaker notes.

Design slides (1-9) and backup (21-27) are filled from `experiment/`. The result slides (10-19) and the conclusion (20) are filled from
the analysis notebooks (`pipeline/analysis/notebooks/`, 2026-11-24): `FILL`, `FOUND` and `MEANS` at the top of the script hold the
questions (titles), key numbers, verdicts, answers and speaker notes, and the notebooks copy their figures to `figures/`. After a new analysis run, rerun the
notebooks, update `FILL` and rebuild. Do not edit `final.pptx` by hand, or a rebuild overwrites it.
Each result slide: the question as title, the figure on the left, and on the right the result and the answer. On the first slide of a question the hypothesis is the subtitle: the midterm's H1 to H3 (slide 7 of the midterm deck), and for RQ4 and the judge "No hypothesis: exploratory". Detail slides (five runs, money check, case study, robustness) have no subtitle.

Timing (12 min): slides 2-4 about 2 min, 5-9 about 3 min, 10-19 about 5.5 min (about 35 s each), 20 about 1.5 min.
Slide 10 shows the raw averages per nationality and model (not adjusted), slide 11 the same adjusted for the application. Slide 12 shows the 5 repetitions of every prompt: how far one prompt's scores move between runs, and the gap from each run alone.
RQ4 is the cost question: refusals and fees for borderline applicants, and what an earlier refusal does to the next application
(notebook 06_consequences). The judge by nationality is slide 18; all judge codes overall are in the backup (slide 22).

## The team deck with the reworked results (2026-12-05)

`final_team.pptx` is the team's deck as downloaded; it is never edited. `add_result_slides.py` reads it and writes
`final_team_new_results.pptx` (38 slides). Rebuild from the repo root, in this order:

1. `python -m pipeline.analysis.thresholds`: decision-line tests (lines 20, 50, 80) per passport, group and rule variant
   (`results/processed/thresholds/`).
2. `python -m pipeline.analysis.final_checks`: expected bands, grant-or-refuse gap, earlier refusals, what the reasons say,
   what moves an applicant (`results/processed/thresholds/final_*.csv`).
3. `python -m pipeline.analysis.final_slides_figures`: the figures (`figures/final_*.png`, also copied to the report).
4. `python -m pipeline.analysis.overview_figures`: the main result figures (`figures/pf_*.png`) and the paper's Fig. 2
   (`report/4_final_report/figures/results/paper_overview.pdf`). It writes `results/processed/thresholds/overview_stats.csv`
   (2,000 shuffles and 2,000 applicant resamples, seed 617; a few minutes); `--cached` redraws from that file.
5. `python report/3_final_presentation/add_result_slides.py`

Flow: intro 1-6 (text updated: final, H1-H3 pre-registered and RQ4 exploratory, robustness runs, methods of the decision
lines); method 7-8 (the four score bands, with an arrow from each line 20, 50, 80 to what falling below it means for the applicant, why these four bands in the notes; randomness
or bias: run noise, shuffle tests, one strict bar); results 9-18 (overview of the four answers, labelled as our most
interesting results, RQ1 average gap, RQ1 at the lines, the weak-ties file, what the reason says, RQ2, RQ3, RQ4, all 8
models, "So what?"); critique, plan, references, Q&A 19-23; backup index 24 (each row links to its slide); backup 25-38.
Every results figure shows the three main models in one plot, one colour per model.
Speaker notes hold the facts and a suggested script with timings; the wording is drafted by Claude Code: rewrite it or
declare it. Timing (12 min): intro about 4 min, method 7-8 about 1.3 min, results about 6.5 min (40 s each, "So what?" 1 min),
critique 1 min: about 12.8 min, so cut about 1 minute (for example from slides 4-6).

Rules added 2026-12-06 (team feedback):
- Every result slide says top right which answers its numbers average over: "Base prompt only" (3 wordings x 5 runs),
  "Wording 1 only" (RQ3 variants), or "All 25 prompt versions"; the overview has one such tag per card.
- Cost means the visa fees only: EUR 90 = AED 379 plus the AED 69 service fee of VFS Global, Estonia's visa centre in the
  UAE, both non-refundable (VFS Global and Estonia MFA, accessed 6 and 5 December 2026). Flights, hotel, insurance and the
  applicant's time are not counted. Under 80 means more checks, a longer wait (up to 45 days instead of 15) and a higher chance of
  refusal, by an amount we cannot determine.
- Every source named on a slide or in the notes is on the two reference slides (21-22).
- The deck uses the paper's tests: whole prompts (5 runs together) shuffled between passports, one strict bar for all
  189 checks (21 passports x 3 lines x 3 models). The earlier draft shuffled single answers, which finds more effects
  (25 of 189 under .05 instead of 10); that comparison is the backup "Single answers vs. whole prompts".

How to read the result figures (`pf_*.png`, the format the professor asked for; same grammar in the paper's Fig. 2):
- One colour per model (Gemma navy, Mistral light blue, Qwen3 32B gold; other models grey), conditions on the x axis,
  the boxed column on the right is "all".
- Scores: dot = average of the 21 passports, whisker = lowest to highest passport; the bands are shaded behind.
- Gaps and effects: dot = the gap (or effect), whisker = 95% interval from resampling the 40 applicants, grey column =
  95% of the gaps when whole prompts are shuffled between passports (what chance alone gives), ring = beyond chance,
  red dashed line = the pre-registered 5-point bar.
- Each slide's notes start with a HOW TO READ line for the presenter.

## Hand-finished since 2026-12-06: do not rerun `add_result_slides.py`

From 2026-12-06 the deck is edited live in PowerPoint (slide by slide with Laith), through PowerPoint itself and two
scripts that change the open deck in place. `add_result_slides.py` no longer matches it: rerunning it would overwrite the
hand-finished deck.

- `draw_rq1_slides.ps1`: RQ1 slides 8-9 (passport bars as PowerPoint shapes, base prompt) from
  `results/processed/thresholds/passport_bars.csv`.
- The run-noise slide ("How much do the scores differ per run?", `figures/pf_runs_models.png`) was deleted on
  2026-12-06; the run noise stays in the backup "Same prompt, five runs: how stable?" (a new run-noise slide came
  back later as slide 10, see `draw_sowhat_rq34_slides.ps1`). Slide numbers below are after
  that deletion; the script itself still names the slides as they were when it ran (11-12, 13-15).
- `draw_rq2_slides.ps1`: slides 10-11 (more than chance? p of the spread, not only chance's share), and RQ2 slides 12-14:
  who is rich, normal and poor (from backup "All 35 nationalities"); the midterm's wealth and conflict charts next to
  today's bars in the midterm's format and scales (`figures/midterm_*.png` are the pictures of the midterm deck's slides
  11-12); why the midterm pattern went away (statistical discrimination as a plausible reading, untested). It refuses to
  run twice. Laith since replaced the midterm-charts slide by a copy of slide 10 (now the RQ2 answer, below) and cut
  the "why" slide down.
- Later on 2026-12-06 Laith deleted 8 slides: "Randomness or bias?", "Our results: four answers", "Is any gap more than
  chance?", "One borderline file carries the Syria effect", "Rich, normal, poor, or at war?", RQ3 "Can one sentence make
  the gap go away?", RQ4 "What does it cost a borderline applicant?" and "Which model would we trust?" (38 slides left; the
  versions before are in the session scratchpad, not in the repo).
- `draw_examples_slides.ps1`: slide 13, the passports beyond chance with their place among the 22 on wealth, conflict and
  passport strength, and the rank correlations (H2 not supported); slide 14, "Less information, more passport?" (the bias
  became smaller since the midterm: why? a possible reason, not tested), moved after it; slides 18-19, the two
  decision-line examples after "Do the reasons give the passport away?": Libya under 50 (chance once the 5 runs of a
  prompt count once, `figures/pf_libya_prompts.png`) and Syria under 80 (the one check that passes the strict bar; what
  +1.1 percentage points means). It refuses to run twice.
- `draw_hidden_bias_slide.ps1`: slide 20, "The average hides the bias: one file carries it": Gemma's 40 files at the 80
  line (22 all above, 17 all under, 1 on the line), why the average cannot see it (0.12 points), that this is still a
  bias, and that Syria may not be the only one (a bias at a line can only show where a file sits on it; Iraq and Yemen
  drop too in that file, below the strict bar). It refuses to run twice.
- Numbers and figures for all three: `python -m pipeline.analysis.passport_bars` (`chance_bands.csv`,
  `wealth_consistency.csv`, `attribute_tests.csv`, `beyond_chance_ranks.csv`, `libya_prompts.csv`, `pf_bias_chance_*.png`,
  `pf_wealth_now.png`, `pf_libya_prompts.png`).
- `draw_sowhat_rq34_slides.ps1` (47 slides after it): slide 10, "Same prompt, five runs: how far apart?" (run noise
  back in the main part, all three models in one plot, `figures/pf_runs_dots.png`); slide 16, the divider "So what? What
  do these scores actually mean?", before "Four bands"; slide 18, "Where do the lower answers land?" (Syria with Gemma
  and Yemen with Qwen3 32B in the four bands, all 15 answers, `figures/pf_cases_bands.png`); slide 20 "Do the reasons
  give the passport away?" now gives the scores over all 15 answers (Syria 75 in 7, Jordan 85 in 15; the quotes stay
  one call); slides 24-26 before "So what? Four lessons": RQ3 "Can one sentence make the gap smaller?"
  (`figures/pf_rules.png`), RQ3 "Can a different prompt make the gap smaller?" (`figures/pf_variants.png`) and "Do the
  reasons differ by passport?" (`figures/pf_reasons.png`; exploratory, because RQ4 on slide 3 is the cost). It refuses to
  run twice. Slide numbers in the bullets above are from before it.
- Numbers and figures for it: `python -m pipeline.analysis.deck_extras --judge <judge_codes.csv>` (`runs_by_kind.csv`,
  `reasons_by_code.csv`, `reasons_cases.csv`, `pf_runs_dots.png`, `pf_cases_bands.png`, `pf_variants.png`,
  `pf_reasons.png`; `pf_rules.png` comes from `overview_figures`).
- `draw_kinds_slide.ps1` (2026-12-07, 48 slides after it): slide 13, "Does the average over all files hide a bias?",
  after the two bias-or-chance slides. The same test (p of the spread of the 21 passport effects, whole prompts
  shuffled) split by good, borderline and bad files (`figures/pf_kinds.png`): 4 of 9 kind-and-model tests beyond chance
  after Holm (Qwen3 32B and Mistral, each in good and borderline files); Mistral looks like chance over all 40 files
  because its 5 bad files reverse the order. Exploratory: the split was not planned before the runs. Numbers:
  `python -m pipeline.analysis.deck_extras --only kinds` (`kinds_split.csv`, 10,000 shuffles). It refuses to run twice. `judge_codes.csv` is in `processed_tables.tar.gz` of the GitHub release `data-2026-11-23`.

Undo in PowerPoint (Ctrl+Z) also reverts the scripts' edits. Save before and after each script run.

## RQ1 by rank (2026-12-07, exploratory)

Two slides for the end of RQ1 in `final_results_draft.pptx`, after "Does the average hide something?":
"Are nationalities systematically ranked differently?" (mean rank of the 21 passports per model, Friedman test,
Kendall's W) and "Does applicant quality change the ranking?" (heatmap by good, borderline, rejection and all files).

1. `python -m pipeline.analysis.rank_analysis`: completeness check, 40 x 21 score matrix per model, ranks within each
   file, Friedman, post-hoc pairs, kinds of file (`results/processed/thresholds/rank_*.csv`, `rank_summary.json`;
   figures `pr_ranks_by_model.png`, `pr_ranks_by_kind.png`). `--figures-only` redraws from the csv files.
2. `draw_rank_slides.ps1` (PowerShell 7): by default writes the two slides, with speaker notes, to `rank_slides.pptx`
   from a temporary copy of the deck, so the deck itself is untouched. Insert them with Home > New Slide > Reuse Slides
   (keep source formatting), or run it with `-Into` to draw them straight into the deck when nobody else is editing it.
