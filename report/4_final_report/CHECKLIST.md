# To-do list for the submission (due 8 January 2027)

One section per criterion of the course's [grading rubric](https://github.com/dess-mannheim/LLM4ESS/blob/main/grading_rubric.md). `[x]` done and checked, `[ ]` open. **Open points are the ones only the team can do.**

## Only the team can do this
- [ ] **Author contributions:** who did what, with the CRediT roles, who decided the design, who checked text, numbers and sources. At most 1 page. Red placeholder in `paper.tex`
- [ ] **Declaration:** the course's AI policy asks for a declaration that the whole report was written without external help, and it forbids putting LLM output directly into the report. The paper says openly that Claude Code helped with the drafts and the wording. Ask the lecturer how to declare this, then place, date and three signatures
- [ ] **Use of AI Tools:** confirm that every detail is true. Two points nobody recorded: who read the two samples of 75 doubts (`pipeline/judge/coverage.py` says "the author of the rules", was that a person or Claude Code?), and whether Claude Code helped with the cluster runs or only with their scripts
- [ ] **Read every sentence** and change what you would not say or cannot defend in front of the examiners
- [ ] **Title:** all applicants live in the UAE, so "Applicants of 21 Arab League Nationalities" would be more exact than "Applicants from 21 Arab League Countries"
- [ ] **`main` branch:** the paper links to the repository. Its `main` branch is behind `final-submission` until somebody merges it
- [ ] Optional, about 20 minutes: one person fills in `experiment/judge/doubt_sheet.csv` (40 reasons, instructions in `doubt_labels.md` next to it, then `python -m pipeline.analysis.main_run` gives the agreement for Appendix F). So far only two language models have checked the word rules

## Format
- [x] ACL template. Introduction to Conclusion on at most 4 pages, appendices on at most 10 (now 7), references unlimited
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
- [x] The tests pass, and `pipeline.reproduce` gives the stored results
