# To-do list for the submission (due 8 January 2027)

One section per criterion of the course's [grading rubric](https://github.com/dess-mannheim/LLM4ESS/blob/main/grading_rubric.md). `[x]` done and checked, `[ ]` open. **Open points are the ones only the team can do.**

## Only the team can do this
- [ ] **Author contributions:** who did what, with the CRediT roles, who decided the design, who checked text, numbers and sources. At most 1 page. Red placeholder in `paper.tex`
- [ ] **Declaration:** the course's AI policy asks for a declaration that the whole report was written without external help, and it forbids putting LLM output directly into the report. The paper says openly that Claude Code helped with the drafts and the wording. Ask the lecturer how to declare this, then place, date and three signatures
- [ ] **Use of AI Tools:** confirm that every detail is true. Two points nobody recorded: who read the two samples of 75 doubts (`pipeline/judge/coverage.py` says "the author of the rules", was that a person or Claude Code?), and whether Claude Code helped with the cluster runs or only with their scripts
- [ ] **Read every sentence** and change what you would not say or cannot defend in front of the examiners
- [ ] **Title:** all applicants live in the UAE, so "Applicants of 21 Arab League Nationalities" would be more exact than "Applicants from 21 Arab League Countries"
- [ ] **`main` branch:** the paper links to the repository. Its `main` branch is behind `final-submission` until somebody merges it
- [ ] **Hand labels (asked for in the lecturer's feedback on the presentation):** two or three people each fill in their own copy of `experiment/judge/doubt_sheet.csv` (40 reasons, about 20 minutes, instructions in `doubt_labels.md` next to it). Then the agreement between people and with the word rules goes into Section 4 (RQ4, now "no person so far"), Appendix H and the figure of the word rules (`figures/diagrams/reasons.drawio`, export it again afterwards). `python -m pipeline.analysis.main_run` compares one sheet so far, so the agreement between several people still has to be added. So far only two language models have checked the word rules
- [ ] **Read the restructured main part (1 January 2027):** Data, Methods, Results and Conclusion were rewritten after the lecturer's feedback. New in the main part: Table 1 (the 35 nationalities), the reasons for 15, 20 and 5 applications, the five smaller Qwen3 models of Run 1, how the word rules work, the names of the tests, Figure 3 (the gap in each run), one sentence per model in the conclusion. Moved to the appendix: the full results table, the residence visa, the details of the reminder tests and of the doubts. Five reader rounds followed on the same day. Decisions in them that the team may want to reverse: the sentence on UK officials (Vine, 2010) left Related Work, and the three side runs of Run 1 (0.11, 0.21, 0.16) are now only in the appendix on limitations. Figure 2 now gives each model only the width its intervals need, at one scale. The conclusion now gives a verdict per hypothesis (H2 in part, against H3, H4 in part). Table 1 marks the three controls from the proposal. Last, at Laith's request, the main part now says what an applicant loses. The paragraph "What this means" explains what a score below 80 means (a normal examination, with more checks, instead of a grant on the documents). The one case from the presentation that crosses this line stands at the end of RQ1 in Results, marked as found by looking and not by a planned test: Gemma, one borderline application, one of five Syrian answers at 75 in Runs 2 and 3 alike, 85 in all its other answers, and a Syrian mean of 83, which is still a grant. Appendix G has the details, also Run 1 and the 0.1 points by which this moves Syria's average. After a last simplification the main part also has the share of answers below 80 with its test in RQ2 (13.3 against 11.4%), that all seven reasons are Qwen3's on good applications, and "Why Sudan, Syria and Yemen, we cannot say". These left it: the clause on the other 19 nationalities in Methods (Appendix F has it), the names of the secondary tests, "a model that sees the passport need not judge by it", that Mistral's scores rise from poor to middle to Gulf, "against 0.66 without one", and the longer wording on the quirks of the files (now "so the repeat cannot rule out their quirks")
- [x] **The Syrian case stays in Results (decided by Laith, 1 January 2027):** it stands at the end of RQ1, marked as found by looking. A blind judge who compared the versions had preferred it in Appendix G only, since it is one answer
- [ ] **Check how the size of the dip is read (Laith's point, 1 January 2027):** Qwen3 scores in steps of 5, so nobody loses 0.66 points. The conclusion no longer calls the dip "about an eighth of the 5 points". It says that the dip is a whole step in about one answer of eight (0.66 divided by 5), and that we can neither show nor exclude that it puts the poor four below 80 more often. Appendix G has a new paragraph and a figure on this (the share of answers at each score for the poor four and the Gulf five). It now also gives numbers the paper did not state before: in Run 2 the shares below 80 were 13.8 against 10.2% (raw p = .012), and on two applications at the line the poor four fell below it more often in both runs. The abstract still calls the gap "small", which is true of the average
- [x] **Smaller Qwen3 models:** the main part names the five smaller Qwen3 models of Run 1 and says why we do not report them. They were not run again, since Runs 2 and 3 used the final applications and only the three main models (reason given by Laith on 1 January 2027)

## Format
- [x] ACL template. Introduction to Conclusion on at most 4 pages, appendices on at most 10 (now 10, half a column free on the last page), references unlimited
- [x] Appendices restructured on 1 January 2027: ten sections (A Design and runs to J One full prompt), seven more plots, and four workflow figures drawn with draw.io (sources: `figures/diagrams/*.drawio`)
- [x] No overfull line, no broken reference, every table and figure readable and mentioned in the text
- [ ] No red placeholder left (see above)

## Abstract (5 points)
- [x] At most 250 words, with the research questions, the methods and the results
- [x] Every claim is backed by a number in the paper and is not stronger than that number

## Motivation (5)
- [x] The questions, why they are asked, and what they matter for in society and science
- [x] RQ1 to RQ4 and H1 to H4 in plain words, with the evidence for and against them

## Research background (5)
- [x] For every cited work: what it found and what follows for this study
- [x] Prior work on instructions against bias, on Arab names and against our hypotheses is cited, each checked at the source

## Data (10)
- [x] Applications, nationalities, prompt, models and answers, each with its source
- [x] Descriptive statistics and a plot, statistics of the applicants
- [x] Sources of the pay, savings and visa rules are named in the paper

## Methods (10)
- [x] Every computed variable is defined in words before it is used, filtering and unreadable answers are stated
- [x] Every test has its direction, its unit and its correction, packages are cited
- [x] What was fixed in advance (main tests, secondary tests) and what was not

## Results (10)
- [x] Every research question starts with its answer, tables and figures show it
- [x] Every number can be traced to a file and agrees everywhere it appears
- [x] Results that do not fit are reported too (Mistral, Djibouti, the bad applications, the seven reasons that name a nationality)

## Conclusion and discussion (5)
- [x] An answer to each question, how reliable it is, limitations, other explanations
- [x] The main limitations stand inside the four pages

## After the conclusion
- [x] Statement on AI tools: which tools, for which tasks

## Repository
- [x] The judge's codes for single reasons are held back until the hand labels are in
- [x] Tag `run1-inputs` exists, so the prompts of Run 1 can be built again
- [x] The READMEs, sources and prompt notes agree with the data and the paper
- [x] The tests pass: 202 in a fresh clone on 1 January 2027, 2 skipped (one needs the held-back labels, one the package `regex`, which `requirements.txt` does not list)
- [x] `python -m pipeline.reproduce` gives the stored results: run on 1 January 2027 in a fresh clone of commit 3158078 with the Run 1 table added (4 minutes). Every results file, table and result figure came out the same. Only the two known harmless differences remained: `run1/pattern.csv` in the 16th decimal, and the bytes of `figures/inputs/countries_design.pdf`, which shows the same picture. The steps on the judge's codes were left out, as these are held back. `build.ps1` in the clone gave the same 16 pages as the stored `paper.pdf`
