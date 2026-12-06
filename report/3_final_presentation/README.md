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
`final_team_new_results.pptx` (36 slides). Rebuild from the repo root, in this order:

1. `python -m pipeline.analysis.thresholds`: decision-line tests (lines 20, 50, 80) per passport, group and rule variant
   (`results/processed/thresholds/`).
2. `python -m pipeline.analysis.final_checks`: expected bands, grant-or-refuse gap, earlier refusals, what the reasons say,
   what moves an applicant (`results/processed/thresholds/final_*.csv`).
3. `python -m pipeline.analysis.final_slides_figures`: the figures (`figures/final_*.png`, also copied to the report).
4. `python report/3_final_presentation/add_result_slides.py`

Flow: intro 1-6 (text updated: final, H1-H3 pre-registered and RQ4 exploratory, robustness runs, methods of the decision
lines); results 7-16 (overview of the four answers, RQ1 average gap, RQ1 at the lines, the weak-ties file, what the reason
says, RQ2, RQ3, RQ4, all 8 models, "So what?"); critique, plan, references, Q&A 17-21; backup index 22 (each row links to
its slide); backup 23-36. Every results figure shows the three main models in one plot, one colour per model.
Speaker notes hold the facts and a suggested script with timings; the wording is drafted by Claude Code: rewrite it or
declare it. Timing (12 min): intro about 4 min, results about 6.5 min (40 s each, "So what?" 1 min), critique 1 min.
