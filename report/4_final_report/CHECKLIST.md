# To-do list for the submission (due 8 January 2027)

One section per criterion of the course's [grading rubric](https://github.com/dess-mannheim/LLM4ESS/blob/main/grading_rubric.md). `[x]` done and checked, `[ ]` open.

## Format
- [ ] ACL template; Introduction to Conclusion on at most 4 pages; appendices at most 10 pages; references unlimited
- [ ] No red placeholder, no overfull line, no broken reference; every table and figure is readable and mentioned in the text

## Abstract (5 points)
- [ ] At most 250 words, with the research questions, the methods and the results
- [ ] Every claim is backed by a number in the paper and is not stronger than that number

## Motivation (5)
- [ ] The questions, why they are asked, and what they matter for in society and science
- [ ] RQ1 to RQ4 and H1 to H4 in plain words, with what was known when they were written

## Research background (5)
- [ ] For every cited work: what it found and what follows for this study
- [ ] Prior work on shared seeds, on instructions against bias and on Arab names is cited; no claim of being first without a source

## Data (10)
- [ ] Applications, nationalities, prompt, models and runs, each with its source
- [ ] Descriptive statistics and a plot; statistics of the applicants
- [ ] Sources of the pay, savings and visa rules are named in the paper

## Methods (10)
- [ ] Every computed variable is defined in words before it is used; filtering and unreadable answers are stated
- [ ] Every test has its direction, its unit and its correction; packages are cited
- [ ] What was fixed in advance and what was not

## Results (10)
- [ ] Every research question starts with its answer; tables and figures show it
- [ ] Every number can be traced to a file and agrees everywhere it appears
- [ ] Results that do not fit are reported too (Mistral, Djibouti, the bad applications)

## Conclusion and discussion (5)
- [ ] An answer to each question, how reliable it is, limitations, other explanations
- [ ] The main limitations stand inside the four pages

## After the conclusion
- [ ] Author contributions with the CRediT roles, at most 1 page (**only the team can write this**)
- [ ] Statement on AI tools: which tools, for which tasks
- [ ] Declaration, worded and signed by the team (**only the team can sign**)

## Repository
- [x] The judge's codes for single reasons are held back until the hand labels are in
- [x] Tag `run1-inputs` exists, so the prompts of Run 1 can be built again
- [ ] The READMEs, sources and prompt notes agree with the data and the paper
- [ ] The tests pass, and `pipeline.reproduce` gives the stored results
