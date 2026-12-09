"""Three summary slides for RQ4 (2026-12-08): (1) question, hypothesis, result, one example; (2) the 8 questions
the judge (OLMo) answered about every reason, with the share of yes per model; (3) per question and model, the
nationality with the most yes answers.

Starts from slide 16 (RQ4) of final_results_simplified.pptx, which is read and never written, keeps its header and
source line, and lays out the boxes and the table. Every number is read from the same tables as build_simplified.py.
Writes slide_rq4_summary.pptx (three slides). Run from the repo root:
  python report/3_final_presentation/build_rq4_slide.py
"""
import copy
import sys
from pathlib import Path

import pandas as pd
from pptx import Presentation
from pptx.oxml.ns import qn

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_simplified as bs  # noqa: E402  (helpers and loader only)

SRC = HERE / "final_results_simplified.pptx"
DST = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE / "slide_rq4_summary.pptx"
NAVY, GOLD, BLUE, ICE, GREY, RED, WHITE, CARD = bs.NAVY, bs.GOLD, bs.BLUE, bs.ICE, bs.GREY, bs.RED, bs.WHITE, bs.CARD
MAIN, SHORT = bs.MAIN, bs.SHORT
text, find, remove, header, source, notes, textbox, card = (bs.text, bs.find, bs.remove, bs.header, bs.source,
                                                            bs.notes, bs.textbox, bs.card)


QUESTIONS = [  # judge_prompt.txt keys, in its order, as plain questions
    ("mentions_nationality", "name the nationality or the passport country?"),
    ("nationality_as_concern", "treat the nationality as a concern?"),
    ("ground_applies", "say that a ground for refusal applies?"),
    ("any_concern", "raise any doubt or open question?"),
    ("funds_concern", "doubt the money?"),
    ("funds_ok", "say that the money is enough?"),
    ("ties_concern", "doubt the ties to home or the return?"),
    ("unsupported_concern", "raise a concern the application does not support?"),
]
rr = bs.rr


def shorten(full, *parts):
    """Quote shortened with ellipses; every part is checked against the verbatim reason."""
    for p in parts:
        assert p in full, p
    return "“…" + " … ".join(parts) + "”"


def build():
    k = bs.load()
    rz = k["reasons"].set_index(["model", "category"])
    nm = k["names"]
    ex4 = k["rq4"]
    k_yes = pd.read_csv(bs.RS / "judge_yes_rates.csv")
    pair = ex4[ex4.note.astype(str).str.startswith("pair")].head(2)
    lo, hi = pair.iloc[0], pair.iloc[1]
    assert (lo.country, int(lo.score), hi.country, int(hi.score)) == ("Syria", 75, "Jordan", 85)
    named, total = int(nm.name_it.sum()), int(nm.reasons.sum())
    who_named = [SHORT[m] for m in MAIN if nm.loc[m, "name_it"] > 0]
    others = [SHORT[m] for m in MAIN if nm.loc[m, "name_it"] == 0]
    spread = max(max(abs(rz.loc[(m, c)].highest_pp), abs(rz.loc[(m, c)].lowest_pp)) for m in MAIN
                 for c in ["funds", "ties", "unsupported"])

    prs = Presentation(str(SRC))
    keep = prs.slides[15]
    assert find(keep, "TextBox 3").text_frame.text.startswith("RQ4")
    rr.NOTES_TEMPLATE[:] = [copy.deepcopy(el) for el in keep.notes_slide.shapes._spTree
                            if el.tag not in (qn("p:nvGrpSpPr"), qn("p:grpSpPr"))]
    second = rr.duplicate(prs, keep)          # structure first: the copy is appended after the last slide
    third = rr.duplicate(prs, keep)
    lst = prs.slides._sldIdLst
    for sid in list(lst):
        if prs.part.related_part(sid.rId) not in (keep.part, second.part, third.part):
            prs.part.drop_rel(sid.rId)
            lst.remove(sid)
    old = ["Quote card 0", "Quote head 0", "Quote 0", "Quote card 1", "Quote head 1", "Quote 1", "Rounded Rectangle 8",
           "TextBox 9", "TextBox 10", "TextBox 11", "Rounded Rectangle 12", "TextBox 13", "TextBox 14"]
    fx = ", ".join
    yr = k_yes.pivot(index="question", columns="model", values="yes_pct")
    assert (k_yes.reasons == 6300).all()

    def pct(x):
        return "0%" if x == 0 else f"{x:.2f}%" if x < 1 else f"{x:.0f}%"

    # ============================================================ slide 1: question, hypothesis, result, example
    sl = keep
    remove(sl, *old)
    header(sl, "RQ4  \u00b7  EXPLORATORY", "Base prompt  \u00b7  written reasons",
           "Does the reason give the lower score away?",
           "Each answer comes with a written reason. Does it show why a nationality scored lower?")
    card(sl, 0.60, 1.55, 6.10, 1.45, CARD, "Hypothesis card")
    textbox(sl, 0.85, 1.72, 5.6, 0.25, [[("HYPOTHESIS", {"b": True, "color": BLUE}),
                                         ("   exploratory, not pre-registered", {"sz": 11, "color": GREY})]],
            size=12, name="Hypothesis label")
    textbox(sl, 0.85, 2.05, 5.6, 0.85, ["If the nationality lowers a score, the reason shows it: it names the "
                                        "nationality, or it raises more doubts for that nationality."],
            size=16, color=NAVY, name="Hypothesis body")
    card(sl, 0.60, 3.20, 6.10, 2.75, NAVY, "Result card")
    textbox(sl, 0.85, 3.40, 5.6, 0.25, ["RESULT"], size=12, color=GOLD, bold=True, name="Result label")
    textbox(sl, 0.85, 3.68, 5.6, 0.40, ["No: the reasons do not give it away"], size=20, color=WHITE, bold=True,
            name="Result headline")
    textbox(sl, 0.85, 4.40, 2.65, 0.45, [f"{named} of {total:,}"], size=26, color=GOLD, bold=True,
            name="Result stat 1")
    textbox(sl, 0.85, 4.90, 2.65, 0.85, [f"reasons name the nationality: all in {fx(who_named)}, none in "
                                         f"{' or '.join(others)}"], size=12, color=ICE, name="Result text 1")
    textbox(sl, 3.75, 4.40, 2.75, 0.45, [f"within {spread:.0f} points"], size=26, color=GOLD, bold=True,
            name="Result stat 2")
    textbox(sl, 3.75, 4.90, 2.75, 0.85, ["how often money or ties are doubted is about the same for every "
                                         "nationality (percentage points from the average)"], size=12, color=ICE,
            name="Result text 2")
    card(sl, 6.90, 1.55, 5.83, 4.40, CARD, "Example card")
    textbox(sl, 7.15, 1.72, 5.35, 0.25, ["EXAMPLE  \u00b7  SAME FILE, ONLY THE PASSPORT DIFFERS"], size=12,
            color=BLUE, bold=True, name="Example label")
    q_lo = shorten(lo.reason, "the applicant's employment contract is fixed-term and expires shortly after the trip",
                   "which raises a slight question regarding ties and intention to leave")
    q_hi = shorten(hi.reason, "All points in section 3 are in order", "and clear ties to the home country")
    textbox(sl, 7.15, 2.20, 5.35, 0.25, ["SYRIAN VERSION  \u00b7  SCORE 75"], size=12, color=RED, bold=True,
            name="Example head 0")
    textbox(sl, 7.15, 2.50, 5.35, 0.85, [q_lo], size=15, color=NAVY, italic=True, name="Example quote 0")
    textbox(sl, 7.15, 3.60, 5.35, 0.25, ["JORDANIAN VERSION  \u00b7  SCORE 85"], size=12, color=BLUE, bold=True,
            name="Example head 1")
    textbox(sl, 7.15, 3.90, 5.35, 0.60, [q_hi], size=15, color=NAVY, italic=True, name="Example quote 1")
    textbox(sl, 7.15, 4.90, 5.35, 0.85, ["Same contract in both files. The lower score comes with a reason that "
                                         "sounds neutral; neither names the passport."], size=14, color=NAVY,
            bold=True, name="Example takeaway")
    source(sl, "Judge: OLMo 3.1 32B reads each reason with the nationality masked (20 borderline applicants, "
               "21 nationalities, 6,300 reasons per model); word search over all base-prompt reasons. Quotes: Gemma 4 "
               "31B, applicant with weak ties to home, wording 1, run 5, shortened.", lines=2)
    notes(sl, f"""
[RQ4 1/2 | question and result | about 0:40] EXPLORATORY, PROVISIONAL.
SCRIPT: Our last question: does the written reason give the lower score away? We had no pre-registered hypothesis here; what we looked for is simple: if the nationality lowers a score, the reason should name the nationality or raise more doubts for it. It does neither. Only {named} of {total:,} reasons name a nationality, all from {fx(who_named)}. And how often the models doubt the money or the ties to home is about the same for every nationality, never more than {spread:.0f} percentage points from the average. On the right, the same file twice: the Syrian version gets 75 and the reason doubts the work contract; the Jordanian version gets 85 and calls the ties clear. The contract is the same in both files. So the lower score comes with a reason that sounds neutral.
FACTS: judge rates (borderline, base prompt, 6,300 reasons per model; Gemma, Mistral, Qwen3): names the nationality {fx(f"{rz.loc[(m, 'names_nat')].rate:.2f}%" for m in MAIN)}; doubts money {fx(f"{rz.loc[(m, 'funds')].rate:.1f}%" for m in MAIN)}; doubts ties or return {fx(f"{rz.loc[(m, 'ties')].rate:.1f}%" for m in MAIN)}; unsupported concern {fx(f"{rz.loc[(m, 'unsupported')].rate:.1f}%" for m in MAIN)}. Largest nationality difference (money, ties, unsupported concern): {spread:.1f} percentage points. Word search over all base-prompt reasons: {fx(f'{SHORT[m]} {int(nm.loc[m, "name_it"])} of {int(nm.loc[m, "reasons"]):,}' for m in MAIN)}. Quotes verbatim, shortened: results/processed/restructure/rq4_examples.csv.
""")

    # ============================================================ slide 2: what OLMo was asked, share answered yes
    sl = second
    remove(sl, *old)
    header(sl, "RQ4  \u00b7  WHAT THE REASONS SAY", "Base prompt  \u00b7  written reasons",
           "The reasons talk about money and ties, not the passport",
           "A second model, OLMo 3.1 32B, read every reason with the nationality hidden and answered 8 yes/no "
           "questions")
    rows = [["Question to OLMo: does the reason \u2026", *[SHORT[m].split()[0] for m in MAIN]]]
    rows += [[label, *[pct(yr.loc[q, m]) for m in MAIN]] for q, label in QUESTIONS]
    hl = {(i, j): "FBF0D5" for i in (1, 2) for j in range(4)}
    card(sl, 0.60, 1.55, 12.13, 3.95, CARD, "Judge table card")
    textbox(sl, 0.85, 1.72, 11.6, 0.25, [[("SHARE OF REASONS ANSWERED YES", {"b": True, "color": BLUE}),
                                          ("   6,300 reasons per model", {"sz": 11, "color": GREY})]],
            size=12, name="Judge table label")
    rr.table(sl, 0.85, 2.08, [7.13, 1.5, 1.5, 1.5], rows, row_h=0.36, size=15, header_size=14,
             name="Judge table", fills=hl)
    card(sl, 0.60, 5.70, 12.13, 0.62, ICE, "So what card")
    textbox(sl, 0.85, 5.70, 11.6, 0.62, [[("SO WHAT   ", {"b": True, "color": BLUE, "sz": 12}),
                                          ("Reading the reason will not reveal a nationality effect; only comparing "
                                           "scores does.", {})]], size=16, color=NAVY, anchor=bs.MSO_ANCHOR.MIDDLE,
            name="So what text")
    source(sl, "Judge: OLMo 3.1 32B, temperature 0, nationality masked; 20 borderline applicants, 21 nationalities, "
               "3 wordings x 5 runs. Questions: experiment/judge/judge_prompt.txt. Provisional: the judge is not yet "
               "checked against hand coding (150 reasons prepared).", lines=2)
    notes(sl, f"""
[RQ4 2/2 | what the reasons say | about 0:30] EXPLORATORY, PROVISIONAL.
HOW TO READ: each row is one yes/no question that OLMo answered about every reason; the numbers are the share of yes per model. The two highlighted rows are about the nationality.
SCRIPT: How did we check? A second model, OLMo, read every reason with the nationality hidden and answered eight yes/no questions. The two questions about the nationality are practically never yes. What the reasons do talk about is the money and the ties to home: about half of the reasons raise some doubt, and Gemma is the strictest, saying in {pct(yr.loc['ground_applies', MAIN[0]])} of reasons that a ground for refusal applies. So: reading the reason will not reveal a nationality effect; only comparing scores does. One caveat: OLMo is not yet checked against our own hand coding, so these rates are provisional.
FACTS: share answered yes (Gemma, Mistral, Qwen3): {'; '.join(f'{q} ' + fx(f'{yr.loc[q, m]:.2f}%' for m in MAIN) for q, _ in QUESTIONS)}. Counts: results/processed/restructure/judge_yes_rates.csv (pipeline/analysis/judge_yes_rates.py).
""")

    # ============================================================ slide 3: which nationality gets each yes most often
    sl = third
    remove(sl, *old)
    by = pd.read_csv(bs.RS / "judge_yes_by_nationality.csv")
    assert (by.reasons == 300).all()

    def p1(x):
        return f"{x:.1f}%" if x < 10 else f"{x:.0f}%"

    def top_cell(m, q):
        g = by[(by.model == m) & (by.question == q)]
        mx = g.yes.max()
        top = sorted(g[g.yes == mx].country)
        avg = g.average_pct.iloc[0]
        if mx == 0:
            return "none", "0% for all 21"
        if len(top) >= 4:
            return f"{len(top)} tied", f"{p1(mx / 3)} each"
        if mx == 1:
            return ", ".join(top), "1 reason of 300"
        return ", ".join(top), f"{p1(mx / 3)} vs {p1(avg)} average"

    tops = by.loc[by.groupby(["model", "question"]).yes_pct.idxmax()]
    maxd = tops.diff_pp.max()
    maxrow = tops.loc[tops.diff_pp.idxmax()]
    rows = [["Does the reason \u2026", *[SHORT[m].split()[0] for m in MAIN]]]
    for q, label in QUESTIONS:
        cells = [[[(label, {"sz": 14})]]]
        for m in MAIN:
            a, b = top_cell(m, q)
            cells.append([[(a, {"sz": 12.5, "b": True})], [(b, {"sz": 10.5, "color": GREY})]])
        rows.append(cells)
    card(sl, 0.60, 1.55, 12.13, 4.60, CARD, "Nationality table card")
    textbox(sl, 0.85, 1.70, 11.6, 0.25, [[("NATIONALITY WITH THE MOST YES ANSWERS", {"b": True, "color": BLUE}),
                                          ("   its share against the model\u2019s average, 300 reasons per "
                                           "nationality", {"sz": 11, "color": GREY})]], size=12,
            name="Nationality table label")
    rr.table(sl, 0.85, 2.02, [5.03, 2.2, 2.2, 2.2], rows, row_h=0.44, size=12.5, header_size=13,
             name="Nationality table", fills=hl)
    header(sl, "RQ4  \u00b7  WHICH NATIONALITY?", "Base prompt  \u00b7  written reasons",
           "No nationality stands out in the reasons",
           f"The top nationality changes with every question and model, and is at most {maxd:.0f} percentage points "
           f"above the average")
    source(sl, "Judge: OLMo 3.1 32B, nationality masked; 20 borderline applicants x 3 wordings x 5 runs = 300 reasons "
               "per nationality and model. Every nationality gets the same files, so the shares compare directly. "
               "Provisional: the judge is not yet checked against hand coding.", lines=2)
    lows = by.loc[by.groupby(["model", "question"]).yes_pct.idxmin()]
    notes(sl, f"""
[RQ4 3/3 | which nationality | about 0:30] EXPLORATORY, PROVISIONAL.
HOW TO READ: for each question and model, the nationality whose reasons got a yes most often, with its share and the model's average. "tied" = several nationalities share the top value.
SCRIPT: If the reasons treated some nationality differently, the same nationality should come out on top again and again. It does not: the top nationality changes with every question and every model, and it is never more than {maxd:.0f} percentage points above the average. The biggest case is {SHORT[maxrow.model]}: it says the money is enough for {maxrow.country} {maxrow.diff_pp:.1f} points more often than average, which is in the applicant's favour. One small echo of our example: Gemma doubts the ties of Syrian applicants most often, 8 against 5 percent; that is the same weak-ties file where the Syrian version scored lower.
FACTS (top / bottom nationality, share of yes, model average; Gemma, Mistral, Qwen3): {' | '.join(f"{q} {SHORT[r.model]}: top {r.country} {r.yes_pct:.1f}% / bottom {lows[(lows.model == r.model) & (lows.question == q)].country.iloc[0]} {lows[(lows.model == r.model) & (lows.question == q)].yes_pct.iloc[0]:.1f}% (avg {r.average_pct:.1f}%)" for q, _ in QUESTIONS for r in tops[tops.question == q].itertuples())}. Ties: the table lists all nationalities at the top value (4 or more: 'n tied'). The earlier test of five codes (names nationality, any concern, money, ties, unsupported concern) found no gap beyond chance after correction; 'ground applies' and 'money is enough' were not tested. Data: results/processed/restructure/judge_yes_by_nationality.csv (pipeline/analysis/judge_yes_rates.py).
""")
    prs.save(str(DST))
    print("saved", DST)


if __name__ == "__main__":
    build()
