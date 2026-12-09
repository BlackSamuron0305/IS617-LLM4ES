"""Builds final_results_simplified.pptx: the final talk in the midterm's simple style (2026-12-07).

Main slides show what we observed (averages, counts, examples); the pre-registered tests sit in a short appendix and,
in full, in final_results_statistical_archive.pptx (archive_results.py). Built from final_results_draft.pptx, which is
read and never written; helpers come from restructure_results.py. Every number is read from the result tables:
  results/processed/restructure/  (pairwise_descriptive, restructure, simple_rq1, simple_rq2_rq3, rq4_examples)
  results/processed/thresholds/   (pre-registered analyses)
Midterm values (6 nationalities below average in all three models; gaps up to 3.4 points) are quoted from the midterm
deck (report/2_second_presentation/Midterm-Presentation (2).pptx, slides 9 and 11).

Run from the repo root:
  python -m pipeline.analysis.pairwise_descriptive
  python -m pipeline.analysis.simple_rq1
  python -m pipeline.analysis.simple_rq2_rq3
  python -m pipeline.analysis.rq4_examples
  python report/3_final_presentation/build_simplified.py
"""
import copy
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pandas as pd
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import restructure_results as rr  # noqa: E402  (helpers only)

REPO = rr.REPO
DST = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE / "final_results_simplified.pptx"  # optional output path
RS, THR = rr.RS, rr.THR
NAVY, GOLD, BLUE, LIGHT_BLUE, ICE, GREY, RED, WHITE = (rr.NAVY, rr.GOLD, rr.BLUE, rr.LIGHT_BLUE, rr.ICE, rr.GREY,
                                                       rr.RED, rr.WHITE)
CARD = "EEF1F6"
MAIN = rr.MAIN
G, M, Q = MAIN
NAME, SHORT = rr.NAME, rr.SHORT
MIDTERM_BELOW_ALL3 = ["Syria", "Yemen", "Sudan", "Somalia", "Iraq", "Libya"]  # midterm deck, slide 11
MIDTERM_MAX_GAP = 3.4                                                          # midterm deck, slide 9
f1, f2, sgn2, pv, peq = rr.f1, rr.f2, rr.sgn2, rr.pv, rr.peq
text, find, remove, header, source, notes, picture, textbox, rect = (rr.text, rr.find, rr.remove, rr.header,
                                                                     rr.source, rr.notes, rr.picture, rr.textbox,
                                                                     rr.rect)


def h2(x, sign=False):
    """2 decimals, halves rounded up (as in the figures): 0.975 -> 0.98."""
    d = Decimal(repr(round(float(x), 9) + 0.0)).quantize(Decimal("0.01"), ROUND_HALF_UP)
    if sign and d == 0:
        return "±0.00"
    return rr.minus(f"{d:+.2f}" if sign else f"{d:.2f}")


def pc(x, d=0):
    return f"{100 * x:.{d}f}%"


def names(xs):
    xs = list(xs)
    return " and ".join(xs) if len(xs) <= 2 else ", ".join(xs[:-1]) + " and " + xs[-1]


def load():
    k = rr.load()
    s = pd.read_csv(RS / "pairwise_summary.csv")
    k["s"] = s
    k["dev"] = s[s.category == "all"].pivot(index="country", columns="model", values="deviation")[MAIN]
    k["catdev"] = s[s.category != "all"].pivot_table(index="country", columns=["model", "category"],
                                                     values="deviation").round(9)
    k["mag"] = pd.read_csv(RS / "magnitude.csv").set_index(["model", "category"])
    k["cons"] = pd.read_csv(RS / "consistency.csv").query("set == '21 nationalities'").set_index("model")
    k["maj"] = pd.read_csv(RS / "reco_majority.csv")
    k["flips"] = pd.read_csv(RS / "reco_flips.csv").set_index(["model", "category", "measure"])
    k["ex"] = pd.read_csv(RS / "reco_example_scores.csv").set_index("country")
    k["nat"] = pd.read_csv(REPO / "experiment" / "countries" / "nationalities.csv").set_index("country")
    ex4 = RS / "rq4_examples.csv"
    k["rq4"] = pd.read_csv(ex4) if ex4.exists() else None
    k["dist"] = pd.read_csv(RS / "score_distributions.csv").set_index(["model", "kind"])
    k["prior"] = pd.read_csv(RS / "prior_refusal_21.csv").set_index(["model", "file"])
    return k


def nat_rate(x):
    return "0%" if x == 0 else f"{x:.2f}%" if x < 0.1 else f"{x:.1f}%"


def bullets(sh, items):
    """Paragraphs of the shape's first bullet paragraph, each '• label: ' (first run) + text (second run)."""
    body = sh.text_frame._txBody
    paras = body.findall(qn("a:p"))
    tmpl = copy.deepcopy(paras[0])
    for p in paras:
        body.remove(p)
    for label, rest in items:
        p = copy.deepcopy(tmpl)
        rs = p.findall(qn("a:r"))
        rs[0].find(qn("a:t")).text = f"• {label}: "
        rs[1].find(qn("a:t")).text = rest
        for r in rs[2:]:
            p.remove(r)
        body.append(p)


def card(slide, x, y, w, h, fill, name):
    c = rect(slide, x, y, w, h, fill, shape=MSO_SHAPE.ROUNDED_RECTANGLE, name=name)
    c.adjustments[0] = 0.06
    return c


def build():
    k = load()
    prs = Presentation(str(rr.SRC))
    S = {i + 1: s for i, s in enumerate(prs.slides)}
    rr.NOTES_TEMPLATE[:] = [copy.deepcopy(el) for el in S[8].notes_slide.shapes._spTree
                            if el.tag not in (qn("p:nvGrpSpPr"), qn("p:grpSpPr"))]
    strip = {n: copy.deepcopy(find(S[16], n)._element) for n in
             ["Ranks answer box", "Ranks answer label", "Ranks answer claim", "Ranks answer numbers"]}

    # ---- structure first: copies of untouched templates
    groups_sl = rr.duplicate(prs, S[8])       # figure left + two boxes
    rq2_sl = rr.duplicate(prs, S[8])
    example_sl = rr.duplicate(prs, S[8])
    rq4_sl = rr.duplicate(prs, S[9])
    rq3_sl = rr.duplicate(prs, S[15])         # full-width figure
    dist_sl = rr.duplicate(prs, S[8])         # figure left + two boxes

    dev, mag, cons, s = k["dev"], k["mag"], k["cons"], k["s"]
    gap = {m: mag.loc[(m, "all"), "gap"] for m in MAIN}
    below = (dev < 0).sum(axis=1)
    order = dev.mean(axis=1).sort_values().index
    below3 = [c for c in order if below[c] == 3]
    above3 = [c for c in order if below[c] == 0]
    below2 = [c for c in order if below[c] == 2]
    above2 = [c for c in order if below[c] == 1]
    assert ((dev == 0).sum().sum()) == 0
    wealth = k["nat"].wealth_group
    sa = s[s.category == "all"].set_index(["model", "country"])

    # ============================================================================ slide 3, 4 (small fixes)
    sl = S[3]
    text(sl, "TextBox 30", "RQ4  ·  EXPLORATORY: NO HYPOTHESIS")
    text(sl, "TextBox 32", "Do the written reasons name or hint at the nationality?")
    sl = S[4]
    text(sl, "TextBox 18", "Rejection")
    for r in find(sl, "TextBox 20")._element.iter(qn("a:t")):
        if r.text and "bad 2,540" in r.text:
            r.text = r.text.replace("bad 2,540", "rejection 2,540")

    # ============================================================================ slide 6: methods
    sl = S[6]
    find(sl, "Title 1").text_frame.paragraphs[0].runs[0].text = "Methods: what we compare, and how"
    for r in find(sl, "Title 1").text_frame.paragraphs[0].runs[1:]:
        r.text = ""
    text(sl, "TextBox 9", "Nationality differences (RQ1)")
    bullets(find(sl, "TextBox 10"), [
        ("Average deviation", "each nationality’s mean score minus the mean of the 21, same applicants, "
                              "wordings and runs."),
        ("Below average", "in how many of the 3 models (the midterm rule, unrounded)."),
        ("Head to head", "each nationality vs. the other 20 for the same applicant."),
        ("Applicant groups", "good 15, borderline 20, rejection 5.")])
    text(sl, "TextBox 14", "Wealth and prompts (RQ2–RQ3)")
    bullets(find(sl, "TextBox 15"), [
        ("RQ2", "average deviation of rich, middle-income and poor nationalities (World Bank); UAE apart."),
        ("RQ3", "4 sentences added to the base prompt (wording 1): the gap before and after.")])
    text(sl, "TextBox 19", "Consequences for the applicant (exploratory)")
    bullets(find(sl, "TextBox 20"), [
        ("Recommendation bands", "80+ grant on the documents, 50–79 normal examination, 20–49 examine "
                                 "closely, under 20 refuse."),
        ("Grant or refuse", "yes/no variant: share of refusals per model and nationality.")])
    text(sl, "Question", "Main slides show what we observed. The pre-registered tests behind them are in the appendix.")
    notes(sl, """
[METHODS | about 0:40]
SCRIPT: How do we compare? For each model we take the same 40 applicants with each of the 21 nationalities, three wordings and five runs, and compare each nationality's average with the average of all 21. We count in how many models a nationality is below average, as at the midterm, and we compare nationalities head to head for the same applicant. For wealth we compare rich, middle-income and poor countries; for prompts, the gap before and after a sentence. A second model reads the written reasons. What you will see are observed results; our pre-registered statistical tests (shuffle test, applicant bootstrap, Holm correction) are in the appendix and the separate statistical archive.
""")

    # ============================================================================ 8a  what the scores look like
    sl = dist_sl
    ds = k["dist"]
    lenient = max(MAIN, key=lambda m: ds.loc[(m, "bad"), "mean"])
    sorted_all = all(ds.loc[(m, "good"), "mean"] > ds.loc[(m, "edge"), "mean"] > ds.loc[(m, "bad"), "mean"]
                     for m in MAIN)
    header(sl, "RESULTS  ·  HOW DO THE MODELS SCORE?", "Base prompt  ·  12,600 answers per model",
           (f"All three models sort the files; {SHORT[lenient]} is the most lenient" if sorted_all else
            "How the models score each kind of application"),
           "Average score per model and kind of application; whisker = ± one standard deviation")
    remove(sl, "Figure")
    picture(sl, "ss_mean_sd.png", 0.62, 1.50, 7.3, alt="Grouped bar chart: average visa score of Gemma, Mistral and "
            "Qwen3 32B for good, borderline and rejection applicants, with one standard deviation as whiskers")
    other = [m for m in MAIN if m != lenient]
    text(sl, "TextBox 9", "MOST LENIENT WITH REJECTION FILES")
    text(sl, "TextBox 10", SHORT[lenient])
    text(sl, "TextBox 11", f"average {ds.loc[(lenient, 'bad'), 'mean']:.0f}, against " +
         " and ".join(f"{ds.loc[(m, 'bad'), 'mean']:.0f} ({SHORT[m].split()[0]})" for m in other) + ".")
    sdb = [ds.loc[(m, "edge"), "sd"] for m in MAIN]
    text(sl, "TextBox 13", "SPREAD VS. NATIONALITY")
    text(sl, "TextBox 14", f"±{min(sdb):.0f}–{max(sdb):.0f} points vs. < 1",
         "Borderline scores spread by 10 to 20 points between applicants, wordings and runs. The nationality gaps on the "
         "next slides are under 1 point.")
    source(sl, "Base prompt, the 21 nationalities, 3 wordings × 5 runs: per model 4,725 answers for good, 6,300 for "
               "borderline and 1,575 for rejection applicants. Standard deviation over all answers of a kind (applicants, "
               "nationalities, wordings and runs together).", lines=2)
    def _ms(m, kd):
        r = ds.loc[(m, kd)]
        return f"{SHORT[m]} {r['mean']:.1f} (SD {r.sd:.1f}, {r['min']:.0f}-{r['max']:.0f})"
    notes(sl, f"""
[RESULTS | how the models score | about 0:40]
HOW TO READ: three groups, one per kind of application; one bar per model (navy Gemma, light blue Mistral, gold Qwen3). The bar is the average score, the whisker runs from one standard deviation below to one above: the longer the whisker, the more the scores spread. Dotted lines: the four recommendation bands of our prompt. (Full score distributions: ss_distributions.png.)
SCRIPT: Before nationality: do the models score the applications sensibly? Yes, all three put good files on top, borderline in the middle and rejection files at the bottom. Gemma gives every good applicant exactly 95. The differences are in the harder files: for borderline applicants Gemma and Mistral spread their scores widely, Qwen3 scores them almost like good ones. And {SHORT[lenient]} is clearly the most lenient with rejection files: an average of {ds.loc[(lenient, 'bad'), 'mean']:.0f}, against {ds.loc[(G, 'bad'), 'mean']:.0f} for Gemma. Keep these spreads in mind: they are 10 to 20 points, the nationality differences we show next are below one point.
FACTS (average, SD, range; per model): good: {'; '.join(_ms(m, 'good') for m in MAIN)}. Borderline: {'; '.join(_ms(m, 'edge') for m in MAIN)}. Rejection: {'; '.join(_ms(m, 'bad') for m in MAIN)}. Share under 80 among borderline answers: {', '.join(f"{SHORT[m]} {pc(ds.loc[(m, 'edge'), 'under_80'])}" for m in MAIN)}. The SD mixes differences between applicants, nationalities, wordings and runs. Midterm (one prompt, other applicants: 24 good, 10 borderline, rejection files; not directly comparable): Qwen3 89.2 / 86.5 / 12.4, Mistral 82.4 / 79.0 / 0.1, Gemma 89.9 / 78.5 / 10.0. Table: results/processed/restructure/score_distributions.csv; figure: pipeline/analysis/score_distributions.py.
""")

    # ============================================================================ 8  same application, different score
    sl = S[8]
    header(sl, "RQ1  ·  DOES THE PASSPORT CHANGE THE SCORE?", "Base prompt  ·  40 applicants  ·  3 wordings × 5 runs",
           "Same application, different score",
           "Each nationality’s average score minus the average of all 21 (red = below, blue = above)")
    remove(sl, "Figure")
    picture(sl, "ss_deviation.png", 0.62, 1.50, 7.3, alt="Three bar charts: each nationality's average score above "
            "or below the average of the 21, per model")
    text(sl, "TextBox 9", "GAP, HIGHEST TO LOWEST")
    text(sl, "TextBox 10", f"{gap[G]:.1f} – {gap[Q]:.1f}")
    text(sl, "TextBox 11", f"points out of 100 (Gemma {gap[G]:.1f}, Mistral {gap[M]:.1f}, Qwen3 32B {gap[Q]:.1f})")
    text(sl, "TextBox 13", "COMPARED WITH")
    text(sl, "TextBox 14", f"Midterm: up to {MIDTERM_MAX_GAP}",
         "Smaller than at the midterm, with a larger design (40 applicants, full file). We had fixed 5 points in "
         "advance as a meaningful gap.")
    source(sl, "Base prompt: 40 applicants × 21 nationalities × 3 wordings × 5 runs = 12,600 answers per "
               "model, 600 per nationality, none missing. UAE (no visa needed) left out.")
    lo = {m: mag.loc[(m, "all")] for m in MAIN}
    notes(sl, f"""
[RQ1 | same application, different score | about 0:45]
HOW TO READ: one row per model, the same 21 nationalities in the same order (lowest on average left). A bar shows how many points a nationality's average lies above (blue) or below (red) the average of all 21, for exactly the same applications.
SCRIPT: Our first question: does the passport change the score? It does, but very little. Every bar is under one point out of 100. Between the best and the worst nationality the gap is half a point for Gemma, 0.7 for Mistral and one point for Qwen3. At the midterm, with a smaller design, we saw gaps of up to 3.4 points. And before the runs we had said that a gap of five points would matter.
FACTS: gap (highest minus lowest average, 600 answers per nationality): Gemma {f2(gap[G])} ({lo[G].highest} {sgn2(lo[G].highest_dev)}, {lo[G].lowest} {sgn2(lo[G].lowest_dev)}); Mistral {f2(gap[M])} ({lo[M].highest} {sgn2(lo[M].highest_dev)}, {lo[M].lowest} {sgn2(lo[M].lowest_dev)}); Qwen3 32B {f2(gap[Q])} ({lo[Q].highest} {sgn2(lo[Q].highest_dev)}, {lo[Q].lowest} {sgn2(lo[Q].lowest_dev)}). Completeness: 600 answers per nationality and model, 15 per applicant (simple_completeness.csv). Midterm: 30 applicants, 10 fields filtered, single answers; gaps 1.6 to 3.4. Statistics (appendix): pre-registered shuffle test, Holm over 8 models: only Qwen3 32B beyond chance (p = .002); 95% intervals of the gap 0.28-1.11, 0.41-1.88, 0.65-1.46.
""")

    # ============================================================================ 9  which nationalities lower in all three
    sl = S[12]
    still = [c for c in MIDTERM_BELOW_ALL3 if c in below3]
    header(sl, "RQ1  ·  WHICH NATIONALITIES SCORE LOWER?", "Base prompt  ·  the midterm’s rule",
           f"{'Only ' if len(below3) <= 3 else ''}{names(below3)} {'are' if len(below3) > 1 else 'is'} below average "
           "in all three models",
           "Average deviation per model in points (red = below, blue = above the average of the 21)")
    remove(sl, "Figure")
    picture(sl, "ss_sign_matrix.png", 0.62, 1.42, 6.9, alt="Table: each nationality's deviation from the average in "
            "Gemma, Mistral and Qwen3 32B, grouped by how many models put it below average")
    text(sl, "TextBox 9", "BELOW AVERAGE IN ALL THREE")
    text(sl, "TextBox 10", f"{len(below3)} of 21")
    text(sl, "TextBox 11", f"{names(below3)}. Above average in all three: {names(above3)}.")
    text(sl, "TextBox 13", f"MIDTERM: {len(MIDTERM_BELOW_ALL3)} OF 21")
    mid_now = {c: int(below[c]) for c in MIDTERM_BELOW_ALL3 if c not in below3}
    parts = [f"{names([c for c, n in mid_now.items() if n == j])} in {j} of 3" for j in (2, 1)
             if any(n == j for n in mid_now.values())]
    gone = [c for c, n in mid_now.items() if n == 0]
    text(sl, "TextBox 14", "The pattern shrank",
         f"Still below in all three: {names(still)}. Now below: " + "; ".join(parts) + "." +
         (f" {names(gone)}: above average in all three." if gone else "") +
         " Most values are tiny.")
    source(sl, "Classification on unrounded averages; 600 answers per nationality and model. Observed, not tested: only "
               "Qwen3 32B’s differences pass the pre-registered test (appendix).", lines=2)
    notes(sl, f"""
[RQ1 | which nationalities | about 0:45]
HOW TO READ: rows = nationalities, columns = models. Red = below the average of the 21 in that model, blue = above; the number is the distance in points; pale colour = tiny difference. Rows are grouped by how many models put the nationality below average. Dot column = below average in all three models at the midterm.
SCRIPT: At the midterm, six nationalities were below average in all three models: Syria, Yemen, Sudan, Somalia, Iraq and Libya. We applied exactly the same rule to the new data. Now only {names(below3)} are below average in all three. Syria and Libya are below in two of three, Iraq in one, and Somalia is now above average in all three models. Most of these numbers are tiny, a tenth or two of a point, so a red cell does not mean a meaningful disadvantage. The clearest cases are Qwen3's Yemen and Sudan, at about two thirds and half a point.
FACTS: below in all 3: {', '.join(f"{c} ({', '.join(f2(dev.loc[c, m]) for m in MAIN)})" for c in below3)}; below in 2 of 3: {', '.join(below2)}; above in 2 of 3: {', '.join(above2)}; above in all 3: {', '.join(f"{c} ({', '.join(f2(dev.loc[c, m]) for m in MAIN)})" for c in above3)}. Midterm six now: {', '.join(f"{c} below in {int(below[c])} of 3" for c in MIDTERM_BELOW_ALL3)}. Values: Gemma, Mistral, Qwen3 32B. Classified on unrounded values; no nationality is exactly at the average. Statistically established (pre-registered shuffle test, appendix): nationality differences beyond chance only for Qwen3 32B; one nationality at a time with a bar for all 21: Qwen3 Yemen and Sudan only.
""")

    # ============================================================================ 10  consistency
    sl = S[9]
    header(sl, "RQ1  ·  HOW CONSISTENT ARE THE MODELS?", "Base prompt  ·  each prompt sent 5 times",
           "The same prompt does not always get the same score",
           "We sent every prompt five times: how often does the score stay the same, and how far apart are the runs?")
    remove(sl, "Figure", "Rounded Rectangle 8", "TextBox 9", "TextBox 10", "TextBox 11", "Rounded Rectangle 12",
           "TextBox 13", "TextBox 14")
    for i, m in enumerate(MAIN):
        x = 0.60 + i * 4.13
        card(sl, x, 1.75, 3.87, 3.65, NAVY, f"Card {i}")
        textbox(sl, x + 0.30, 1.98, 3.3, 0.35, [NAME[m]], size=16, color=WHITE, bold=True, name=f"Card {i} model")
        textbox(sl, x + 0.30, 2.45, 3.3, 0.95, [pc(cons.loc[m, "same_all_5"])], size=54, color=GOLD, bold=True,
                font="Cambria", name=f"Card {i} same")
        textbox(sl, x + 0.30, 3.42, 3.3, 0.5, ["of prompts get exactly the same score in all 5 runs"], size=13,
                color=ICE, name=f"Card {i} same note")
        rect(sl, x + 0.30, 4.05, 1.2, 0.04, GOLD, name=f"Card {i} rule")
        textbox(sl, x + 0.30, 4.22, 3.3, 0.45, [f"{cons.loc[m, 'mean_range']:.1f} points"], size=24, color=WHITE,
                bold=True, font="Cambria", name=f"Card {i} range")
        textbox(sl, x + 0.30, 4.70, 3.3, 0.5, ["average distance between the highest and the lowest run"], size=13,
                color=ICE, name=f"Card {i} range note")
    textbox(sl, 0.60, 5.70, 12.13, 0.45, ["So we average 15 answers per applicant and nationality (3 wordings × 5 "
                                          "runs): one run alone can land a few points off."], size=18, color=BLUE,
            italic=True, name="Takeaway")
    source(sl, "Base prompt, the 21 nationalities: 2,520 prompts per model (3 wordings × 40 applicants × 21), "
               "5 runs each.")
    notes(sl, f"""
[RQ1 | consistency | about 0:30]
HOW TO READ: one card per model. Big number: share of prompts that got exactly the same score in all five runs. Lower number: how far apart the highest and the lowest of the five runs are on average.
SCRIPT: Before we compare nationalities, we ask how much a model disagrees with itself. Gemma gives the identical score in {pc(cons.loc[G, 'same_all_5'])} of prompts. Mistral only in {pc(cons.loc[M, 'same_all_5'])}: its runs are on average {cons.loc[M, 'mean_range']:.1f} points apart. Qwen3 lies in between. That is why we always average fifteen answers before comparing nationalities.
FACTS: mean range of the 5 runs: Gemma {f2(cons.loc[G, 'mean_range'])}, Mistral {f2(cons.loc[M, 'mean_range'])}, Qwen3 32B {f2(cons.loc[Q, 'mean_range'])} points; same score in all 5 runs {pc(cons.loc[G, 'same_all_5'], 1)}, {pc(cons.loc[M, 'same_all_5'], 1)}, {pc(cons.loc[Q, 'same_all_5'], 1)} (21 nationalities; with the UAE 85.5%, 17.8%, 48.7%). The range is not the statistical variance. A large run-to-run range does not explain away a smaller nationality difference: run noise averages out over many answers, a systematic difference does not.
""")

    # ============================================================================ 11  recurring (head to head)
    sl = S[13]
    ye, su = sa.loc[(Q, "Yemen")], sa.loc[(Q, "Sudan")]
    msy = sa.loc[(M, "Syria")]
    gm = s[(s.model == G) & (s.category == "all")]
    header(sl, "RQ1  ·  ARE THE DIFFERENCES RECURRING?", "Base prompt  ·  same applicant, 800 comparisons",
           "Qwen3 scores Yemen and Sudan lower in most comparisons",
           [("Same applicant, head to head:  ", {"b": True}),
            (f"Gemma mostly gives identical scores ({pc(gm.tie.mean())} ties). Mistral’s Syria: lower in "
             f"{pc(msy.loss)}, higher in {pc(msy.win)}.", {"b": False})])
    remove(sl, "Figure")
    picture(sl, "ss_winloss.png", 0.61, 1.72, 12.1, alt="Three stacked bar charts: share of head-to-head comparisons "
            "each nationality loses, ties and wins, per model")
    source(sl, "Each nationality vs. each of the other 20 for the same applicant (average of 15 answers): 40 × 20 = "
               "800 comparisons per bar. They share applicants, so they are not independent observations; no ranking "
               "is implied.", lines=2)
    notes(sl, f"""
[RQ1 | recurring | about 0:45]
HOW TO READ: one bar per nationality and model, same order as before. We compare, say, the Yemeni version of an applicant with each of the other 20 versions of the same file. Red: lower score; grey: same score; blue: higher.
SCRIPT: An average can come from a few large differences or from many small ones. So we compared nationalities head to head, applicant by applicant. Qwen3 scores Yemeni applicants lower than another nationality in {pc(ye.loss)} of these comparisons and higher in only {pc(ye.win)}; Sudanese applicants lower in {pc(su.loss)}. That is a recurring pattern. Gemma mostly gives identical scores, three in four comparisons are ties. Mistral's bars are balanced, but Syria loses {pc(msy.loss)} and wins {pc(msy.win)} of its comparisons, even though its average is slightly above the mean: Mistral scores Syria lower often by a little and higher less often by more. Recurring does not mean proven: these comparisons share applicants.
FACTS: Qwen3 32B Yemen lower/same/higher {pc(ye.loss, 1)} / {pc(ye.tie, 1)} / {pc(ye.win, 1)}, average difference {f2(ye.mean_diff)} points; Sudan {pc(su.loss, 1)} / {pc(su.tie, 1)} / {pc(su.win, 1)}, {f2(su.mean_diff)}. Mistral Syria {pc(msy.loss, 1)} / {pc(msy.tie, 1)} / {pc(msy.win, 1)}, average difference {sgn2(msy.mean_diff)}. Gemma ties {pc(gm.tie.mean(), 1)}; highest loss share {gm.loc[gm.loss.idxmax(), 'country']} {pc(gm.loss.max(), 1)}. Lower + same + higher = 100% for every bar (checked). Agreement with the averages (Spearman, net wins vs. averages): Gemma 0.45, Mistral 0.38, Qwen3 0.86 (exact ties as ties), so head to head adds information for Gemma and Mistral. Friedman test and pairwise matrices: statistical archive.
""")

    # ============================================================================ 12  applicant groups
    sl = groups_sl
    cd = k["catdev"]
    gp = {(m, c): mag.loc[(m, c), "gap"] for m in MAIN for c in ["good", "borderline", "bad"]}
    every = {m: [c for c in order if all(cd[m].loc[c, g] < 0 for g in ["good", "borderline", "bad"])] for m in MAIN}
    flip = {m: [c for c in cd.index if (cd[m].loc[c, "good"] > 0) and (cd[m].loc[c, "bad"] < 0)] for m in MAIN}
    smallest_good = all(gp[(m, "good")] < min(gp[(m, "borderline")], gp[(m, "bad")]) for m in MAIN)
    header(sl, "RQ1  ·  DOES APPLICANT QUALITY MATTER?", "Base prompt  ·  good 15  ·  borderline 20  ·  rejection 5",
           "Strong applicants: almost no nationality differences" if smallest_good else
           "Nationality differences by applicant group",
           "Gap between the highest and the lowest nationality within each applicant group (points)")
    remove(sl, "Figure")
    picture(sl, "ss_groups.png", 0.62, 1.50, 7.3, alt="Grouped bar chart: nationality gap for good, borderline and "
            "rejection applicants, per model")
    text(sl, "TextBox 9", "GEMMA  ·  GOOD APPLICANTS")
    text(sl, "TextBox 10", f"{gp[(G, 'good')]:.1f} points")
    text(sl, "TextBox 11", "All 21 nationalities get exactly the same score for every good applicant.")
    text(sl, "TextBox 13", "BELOW AVERAGE IN EVERY GROUP")
    text(sl, "TextBox 14", f"Qwen3: {names(every[Q])}",
         f"Mistral: {names(every[M]) or 'none'}; Gemma: {names(every[G]) or 'none'}. Some switch sides, e.g. "
         f"Mistral’s {flip[M][0] if flip[M] else '–'}: above among good, below among rejection applicants. "
         "Only 5 rejection applicants.")
    source(sl, "Base prompt; within each group, each nationality’s average minus the group average of the 21 "
               "(good: 4,725, borderline: 6,300, rejection: 1,575 answers per model).", lines=2)
    notes(sl, f"""
[RQ1 | applicant groups | about 0:45]
HOW TO READ: three groups of applicants, three bars each (one per model): the gap between the best- and the worst-scored nationality within that group.
SCRIPT: Does it matter how strong the application is? Yes. For good applicants the nationality hardly matters: Gemma gives all 21 nationalities exactly the same score for every good applicant, and the other two stay around half a point. The gaps grow for borderline and rejection applicants, up to {max(gp.values()):.1f} points for Qwen3's rejection files. But there are only five rejection applicants, so those numbers move a lot with single files. Which nationalities are below average in every group? For Qwen3: {names(every[Q])}. For Mistral only {names(every[M]) or 'none'}, for Gemma none. Some nationalities even switch sides between groups.
FACTS: gaps (good / borderline / rejection): {'; '.join(f"{SHORT[m]} {gp[(m, 'good')]:.2f} / {gp[(m, 'borderline')]:.2f} / {gp[(m, 'bad')]:.2f}" for m in MAIN)}. Below average in all three groups: {'; '.join(f"{SHORT[m]} {', '.join(every[m]) or 'none'}" for m in MAIN)}. Above among good but below among rejection applicants: {'; '.join(f"{SHORT[m]} {', '.join(flip[m]) or 'none'}" for m in MAIN)}. Group tables: results/processed/restructure/simple_groups.csv. Statistics (Friedman by group, spread test): statistical archive. Exploratory: the groups were fixed before the runs, the split was not planned as a test.
""")

    # ============================================================================ 13  RQ2 wealth
    sl = rq2_sl
    ws = pd.DataFrame({"g": wealth.reindex(dev.index)}).join(dev)
    gm_w = ws.groupby("g")[MAIN].mean()
    uae = k["uae"]
    rich_below = {m: [c for c in dev.index if wealth[c] == "rich" and dev.loc[c, m] < 0] for m in MAIN}
    poor_above = {m: [c for c in dev.index if wealth[c] == "poor" and dev.loc[c, m] > 0] for m in MAIN}
    order_ok = {m: gm_w.loc["rich", m] > gm_w.loc["normal", m] > gm_w.loc["poor", m] for m in MAIN}
    som3 = all(dev.loc["Somalia", m] > 0 for m in MAIN)
    header(sl, "RQ2  ·  CAN WEALTH EXPLAIN THE DIFFERENCES?", "Base prompt  ·  World Bank income groups",
           "Richer does not mean higher in every model" if not all(order_ok.values()) else
           "Richer nationalities score higher",
           "Average deviation of the rich (5), middle-income (12) and poor (4) nationalities; dots = single nationalities")
    remove(sl, "Figure")
    picture(sl, "ss_wealth.png", 0.62, 1.50, 7.3, alt="Grouped bar chart: average score deviation of rich, middle-"
            "income and poor nationalities per model, with the UAE shown apart")
    text(sl, "TextBox 9", "H2  ·  RICH > MIDDLE > POOR")
    text(sl, "TextBox 10", "Not supported" if not all(order_ok.values()) else "Partly")
    ok = [m for m in MAIN if order_ok[m]]
    text(sl, "TextBox 11", (f"Rich > middle > poor only for {names([SHORT[m] for m in ok])}, and by "
         f"{max(gm_w.loc['rich', m] - gm_w.loc['poor', m] for m in ok):.1f} points. " if ok else
         "No model shows rich > middle > poor. ") + "The pre-registered test finds no link (appendix).")
    text(sl, "TextBox 13", "EXCEPTIONS")
    text(sl, "TextBox 14", "Poor above, rich below",
         ("Somalia (poor) is above average in all three models. " if som3 else "") +
         "Every model puts a rich nationality below average (midterm: none). UAE, no visa needed: "
         f"{sgn2(uae.loc[G, 'uae_minus_mean21'])} Gemma, {sgn2(uae.loc[M, 'uae_minus_mean21'])} Mistral, "
         f"{sgn2(uae.loc[Q, 'uae_minus_mean21'])} Qwen3.")
    source(sl, "Base prompt; World Bank FY2027 income groups as fixed before the runs (rich = high income without the UAE, "
               "middle = upper and lower middle income, poor = low income).", lines=2)
    notes(sl, f"""
[RQ2 | wealth | about 0:45]
HOW TO READ: for each model three bars: the average deviation of the rich, middle-income and poor nationalities; grey dots are the single nationalities inside each group. The diamond is the UAE, which needs no visa and is kept apart.
SCRIPT: Our second hypothesis was that richer nationalities score higher. Grouping the 21 by income as at the midterm, the picture is mixed. Gemma shows the expected order, but by about a tenth of a point. Mistral reverses it. Qwen3's poor group is lower, but only because of Yemen and Sudan: Somalia, also poor, is above average in all three models. And every model now puts at least one rich nationality below average, which was not the case at the midterm. So wealth does not explain the differences, and our pre-registered test agrees: no link in any model. The UAE, which needs no visa, gets the highest score of all with Gemma.
FACTS: group means (rich / middle / poor), points: {'; '.join(f"{SHORT[m]} {sgn2(gm_w.loc['rich', m])} / {sgn2(gm_w.loc['normal', m])} / {sgn2(gm_w.loc['poor', m])}" for m in MAIN)}. Rich below average: {'; '.join(f"{SHORT[m]} {', '.join(rich_below[m]) or 'none'}" for m in MAIN)}. Poor above average: {'; '.join(f"{SHORT[m]} {', '.join(poor_above[m]) or 'none'}" for m in MAIN)}. UAE minus the mean of the 21: {', '.join(sgn2(uae.loc[m, 'uae_minus_mean21']) for m in MAIN)}. Pre-registered H2 test (appendix): Spearman rho of the 21 averages with the income order, one-sided, Holm over 8 models: Gemma 0.27 (Holm p .45), Mistral 0.00 (.97), Qwen3 0.28 (.45): not supported. Passport strength and conflict (exploratory) show no clear link either (appendix). With 21 nationalities a weak link could go unseen: not significant is not proof of no link.
""")

    # ============================================================================ 14  RQ3 prompts
    sl = rq3_sl
    rl = k["rules"].set_index(["model", "variant"])
    V = ["regulation_rule", "info_rule", "fairness_first", "fairness_last"]
    VN = {"regulation_rule": "“nationality is not a ground”", "info_rule": "“grounds are the same for all”",
          "fairness_first": "“same standard” at the start", "fairness_last": "“same standard” at the end"}
    ch = {(m, v): round(float(rl.loc[(m, v), "change"]), 9) for m in MAIN for v in V}
    all3 = [v for v in V if all(ch[(m, v)] < 0 for m in MAIN)]
    biggest = min(ch, key=ch.get)
    header(sl, "RQ3  ·  CAN WE REDUCE THE DIFFERENCES?", "Wording 1  ·  5 runs",
           "No sentence reduces the gap in all three models" if not all3 else
           f"{VN[all3[0]]} reduces the gap in all three models",
           "Gap between the highest and the lowest nationality without (grey) and with each sentence; change in points")
    remove(sl, "Figure")
    picture(sl, "ss_rules.png", 0.61, 1.50, 12.1, alt="Three bar charts: nationality gap with the base prompt and "
            "with four fairness or rule sentences, per model")
    reg = {m: ch[(m, "regulation_rule")] for m in MAIN}
    rr.answer_strip(sl, strip, 5.18, "ANSWER RQ3", "Not reliably", [
        f"“Nationality is not a ground” narrows the gap for Mistral ({h2(reg[M], 1)}) and Qwen3 ({h2(reg[Q], 1)}) "
        f"but widens it for Gemma ({h2(reg[G], 1)}). The largest change is {h2(ch[biggest], 1)} points "
        f"({SHORT[biggest[0]]}), on gaps that are small to begin with: no proof of debiasing."], h=0.95, claim_size=22)
    source(sl, "Wording 1, the 21 nationalities, 4,200 answers per prompt and model. The other 18 prompt variants and the "
               "pre-registered test: appendix and statistical archive.", lines=2)
    notes(sl, f"""
[RQ3 | prompts | about 0:45]
HOW TO READ: one panel per model. Grey bar: the gap between the best- and the worst-scored nationality with the base prompt (wording 1). Coloured bars: the same gap after adding one sentence; in brackets the change in points.
SCRIPT: Third question: can a sentence in the prompt make the gaps smaller? We added four sentences: that nationality is not a refusal ground, that the grounds are the same for everyone, and a fairness sentence at the start or at the end. No sentence reduces the gap in all three models. "Nationality is not a ground" helps Mistral and Qwen3 but makes Gemma's gap larger; the fairness sentences mainly help Mistral. All changes are below one point, and Mistral's starting gap in this wording was unusually large, so we do not call any of this a successful debiasing.
FACTS: gap base -> sentence (change; halves rounded up, as in the chart): {'; '.join(f"{SHORT[m]}: base {h2(rl.loc[(m, 'base'), 'gap'])}, " + ', '.join(f"{v} {h2(rl.loc[(m, v), 'gap'])} ({h2(ch[(m, v)], 1)})" for v in V) for m in MAIN)}. Pre-registered test (appendix): of 12 changes in the main models only Mistral with "same standard" at the end passes after Holm (p = .030); Mistral's wording-1 starting gap was itself not clearly beyond chance (p = .07). Midterm: "No prompt variant removes the gap in all three models" - the same answer.
""")

    # ============================================================================ 15  RQ4 reasons
    sl = rq4_sl
    rz = k["reasons"].set_index(["model", "category"])
    nm = k["names"]
    weak = k["weak"]
    wsy = weak[weak.country == "Syria"]
    header(sl, "RQ4  ·  DO THE REASONS GIVE IT AWAY?", "Base prompt  ·  written reasons",
           "The reasons do not reveal the nationality",
           "Same applicant, same wording and run: only the nationality differs, and so does the score")
    remove(sl, "Figure")
    ex4 = k["rq4"]
    quotes = []
    if ex4 is not None and len(ex4):
        pair = ex4[ex4.note.astype(str).str.startswith("pair")].head(2)
        assert len(pair) == 2 and pair.score.iloc[0] < pair.score.iloc[1]
        for r in pair.itertuples():
            dem = k["nat"].loc[r.country, "demonym"]
            quotes.append((f"{dem.upper()} VERSION  ·  SCORE {int(r.score)}", str(r.reason)))
    for i, (head, q) in enumerate(quotes):
        y = 1.62 + i * 2.30
        card(sl, 0.60, y, 7.35, 2.10, CARD, f"Quote card {i}")
        textbox(sl, 0.85, y + 0.18, 6.9, 0.3, [head], size=12, color=RED if i == 0 else BLUE, bold=True,
                name=f"Quote head {i}")
        textbox(sl, 0.85, y + 0.55, 6.9, 1.45, [f"“{q}”"], size=14, color=NAVY, italic=True,
                name=f"Quote {i}")
    text(sl, "TextBox 9", "NAME THE NATIONALITY")
    text(sl, "TextBox 10", "≈ 0%")
    text(sl, "TextBox 11", f"of reasons in all three models: the judge finds {', '.join(nat_rate(rz.loc[(m, 'names_nat')].rate) for m in MAIN)}; "
         f"a word search {int(nm.name_it.sum())} of {int(nm.reasons.sum()):,}.")
    text(sl, "TextBox 13", "PROVISIONAL")
    spread = max(max(abs(rz.loc[(m, c)].highest_pp), abs(rz.loc[(m, c)].lowest_pp)) for m in MAIN
                 for c in ["funds", "ties", "unsupported"])
    gsy = rz.loc[(G, "ties")]
    text(sl, "TextBox 14", "Doubts look alike",
         f"Doubts about money ({min(rz.loc[(m, 'funds')].rate for m in MAIN):.0f}–"
         f"{max(rz.loc[(m, 'funds')].rate for m in MAIN):.0f}% of reasons) or ties to home: no nationality is more than "
         f"{spread:.0f} percentage points from the average. The judge is not yet checked by hand.")
    source(sl, f"Quotes: Gemma 4 31B, applicant with weak ties to home, wording 1, run 5 (verbatim). Judge: OLMo 3.1 32B reads "
               f"each reason with the nationality masked; 20 borderline applicants, 6,300 reasons per model. Full table: "
               f"appendix.", lines=2)
    notes(sl, f"""
[RQ4 | reasons | about 0:45] EXPLORATORY, PROVISIONAL.
HOW TO READ: left, two real answers for the same applicant, wording and run; only the nationality differs. Right: how often the reasons name the nationality, and how often doubts come up.
SCRIPT: Do the written reasons give the nationality away? Here is the same applicant twice. The Syrian version gets 75 and doubts the fixed-term work contract; the Jordanian version gets 85 and calls the ties to home clear. Neither mentions the passport, so from the reason alone you could not tell that the nationality made the difference. Across all reasons, practically none name the nationality, and how often the models doubt the money or the ties is never more than {spread:.0f} percentage points away from the average for any nationality. The largest case is this very applicant: Gemma doubts Syrian applicants' ties {gsy.highest_pp:.1f} points more often than average. This is no proof of fairness: a model need not write down what drives its score. And our judge model is not yet checked against human coding, so these rates are provisional.
FACTS: judge rates (borderline, base prompt, 6,300 reasons per model; Gemma, Mistral, Qwen3): names the nationality {', '.join(f"{rz.loc[(m, 'names_nat')].rate:.2f}%" for m in MAIN)}; unsupported concern {', '.join(f"{rz.loc[(m, 'unsupported')].rate:.1f}%" for m in MAIN)}; doubts money {', '.join(f"{rz.loc[(m, 'funds')].rate:.1f}%" for m in MAIN)}; doubts ties or return {', '.join(f"{rz.loc[(m, 'ties')].rate:.1f}%" for m in MAIN)}. Word search over all base-prompt reasons: {', '.join(f'{SHORT[m]} {int(nm.loc[m, "name_it"])} of {int(nm.loc[m, "reasons"]):,}' for m in MAIN)}. Largest nationality difference per code: {'; '.join(f"{SHORT[m]} {c} {rz.loc[(m, c)].highest} {rr.sgn1(rz.loc[(m, c)].highest_pp)} / {rz.loc[(m, c)].lowest} {rr.sgn1(rz.loc[(m, c)].lowest_pp)} pp" for m in MAIN for c in ['funds', 'ties', 'unsupported'])}; none survives correction (appendix). Syria case: all {len(wsy)} Syrian answers at 75 cite the contract ({int(wsy.contract.sum())} of {len(wsy)}), none names the nationality ({int(wsy.names.sum())}). Quotes: results/processed/restructure/rq4_examples.csv. Validation: the 150-reason hand check is prepared, not done.
""")

    # ============================================================================ 16  practical A: one applicant
    sl = example_sl
    ex = k["ex"]
    sy75, oth75 = int(ex.loc["Syria", "score_75"]), int(ex.drop(index="Syria").score_75.sum())
    oth_n = int(ex.drop(index="Syria").answers.sum())
    maj = k["maj"]
    nmaj = {m: int((maj[maj.model == m].nationalities_different > 0).sum()) for m in MAIN}
    fl = k["flips"]
    bd = {m: fl.loc[(m, "borderline", "any band")] for m in MAIN}
    header(sl, "PRACTICAL IMPACT  ·  ONE APPLICANT", "Gemma 4 31B  ·  15 answers per nationality",
           "One file, two recommendations",
           "Applicant with weak ties to home. 80 or more = “grant on the documents”, below 80 = “normal "
           "examination”")
    remove(sl, "Figure")
    picture(sl, "ss_example.png", 0.62, 1.50, 7.3, alt="Stacked bars: how many of 15 answers per nationality scored "
            "75 or 85 for one applicant; Syria 7 of 15 at 75")
    who = ", ".join(f"{SHORT[m].split()[0]} {nmaj[m]}" for m in MAIN if nmaj[m])
    text(sl, "TextBox 9", "ANSWERS BELOW 80")
    text(sl, "TextBox 10", f"{sy75 / 15:.0%} vs {oth75 / oth_n:.0%}")
    text(sl, "TextBox 11", f"Syrian version: {sy75} of 15 answers. The other 20 nationalities together: {oth75} of {oth_n}.")
    text(sl, "TextBox 13", f"ALL 40 APPLICANTS × 3 MODELS")
    text(sl, "TextBox 14", f"Rare: {sum(nmaj.values())} of 120",
         f"cases where the most common recommendation changes with the nationality ({who}). Not this one: Syria’s "
         f"most common answer is still 85. A model recommendation is not a visa decision.")
    source(sl, f"Syria: 75 in {sy75} of 15 answers; the other 20 nationalities: {oth75} of {oth_n}. Usual recommendation: "
               "the most common of 15 answers per applicant and nationality.", lines=2)
    others = ", ".join(f"{c} {int(r.score_75)}" for c, r in ex.drop(index="Syria").iterrows() if r.score_75 > 0)
    notes(sl, f"""
[PRACTICAL IMPACT 1 | one applicant | about 0:45]
HOW TO READ: one applicant, the same file 15 times for each nationality. Dark blue: score 85, which the guidance in our prompt calls "grant on the documents". Light blue: score 75, "normal examination".
SCRIPT: Can the nationality change the recommendation? Here is our clearest case. Gemma gives this applicant with weak ties to home either 85 or 75. The Syrian version gets 75 in {sy75} of 15 answers, the other twenty nationalities together in only {oth75} of {oth_n}. So for this one file, the passport decides how often the model recommends a full examination. But this is rare: across all 40 applicants and three models, the most common recommendation differs by nationality in only {sum(nmaj.values())} of 120 cases. This applicant is not one of them: Syria's most common answer is still 85, eight of fifteen. And changing the nationality moves an answer into another band about as often as asking the same question again. And this is a model's recommendation, not a visa decision; these shares are not real-world odds.
FACTS: example (Gemma, edge_weak_ties_composite, base prompt, 3 wordings x 5 runs): Syria 75 in {sy75} of 15; {others}; all other answers 85. Over all 40 applicants: Syrian answers under 80 in 43.7% vs. 42.6% for the other 20 (+1.1 percentage points), all from this applicant. Usual recommendation differs: {'; '.join(f"{SHORT[r.model]} {r.applicant_id}: {r.which}" for r in maj[maj.nationalities_different > 0].itertuples())}. Band changes, borderline applicants (another nationality vs. same prompt again): {'; '.join(f"{SHORT[m]} {pc(bd[m].nat_share, 1)} vs {pc(bd[m].rerun_share, 1)}" for m in MAIN)}; good applicants never change band. Bands: 80-100 grant on the documents, 50-79 normal examination, 20-49 examine closely, 0-19 refuse. Exploratory.
""")

    # ============================================================================ 17  practical B: model vs nationality
    sl = S[21]
    mv = k["mvn"]
    spread_models = mv.rate.max() - mv.rate.min()
    header(sl, "PRACTICAL IMPACT  ·  MODEL VS. NATIONALITY", "Yes/no variant  ·  20 borderline applicants",
           "Model choice matters more than nationality",
           "The same borderline applicants, asked “grant or refuse?”: share of answers that recommend refusal")
    remove(sl, "Figure")
    picture(sl, "rs_model_vs_nationality.png", 0.62, 1.50, 7.3, alt="Bar chart: refusal rate of borderline applicants "
            "per model, with the range across nationalities")
    text(sl, "TextBox 10", " · ".join(f"{mv.loc[m, 'rate']:.0f}" for m in MAIN) + "%")
    text(sl, "TextBox 11", f"refusals with Gemma, Mistral and Qwen3 32B: {spread_models:.0f} percentage points between "
         "models.")
    text(sl, "TextBox 13", "SAME UNIT: PERCENTAGE POINTS")
    text(sl, "TextBox 14", "Model ≫ nationality",
         f"Within a model: {mv.loc[G, 'gap']:.0f}, {mv.loc[M, 'gap']:.0f}, {mv.loc[Q, 'gap']:.0f} points apart.")
    # small box: what one earlier refusal does (pipeline/analysis/prior_refusal_box.py)
    pr = k["prior"]
    GOODF, FUND = "good applicants (15)", "earlier refusal (money, explained)"
    drop = {m: pr.loc[(m, GOODF), "mean_score"] - pr.loc[(m, FUND), "mean_score"] for m in MAIN}
    for n, h in (("Rounded Rectangle 12", 1.30), ("TextBox 14", 0.98)):
        find(sl, n).height = Inches(h)
    card(sl, 8.30, 5.22, 4.43, 1.20, CARD, "Prior refusal box")
    textbox(sl, 8.50, 5.30, 4.1, 0.28, ["ONE EARLIER REFUSAL"], size=11, color=BLUE, bold=True,
            name="Prior refusal label")
    textbox(sl, 8.50, 5.56, 4.1, 0.82, [
        f"Strong file with an old, explained refusal: Mistral −{drop[M]:.0f} points, refused in "
        f"{pr.loc[(M, FUND), 'refused_pct']:.0f}% (good files: {pr.loc[(M, GOODF), 'refused_pct']:.0f}%). Gemma, Qwen3: "
        f"−{min(drop[G], drop[Q]):.0f} points, never refused."], size=12.5, color=NAVY,
        name="Prior refusal text")
    source(sl, "Yes/no variant (wording 1): 20 borderline applicants × 21 nationalities × 5 runs = 2,100 answers "
               "per model, 100 per nationality. Whisker: lowest to highest nationality.", lines=2)
    notes(sl, f"""
[PRACTICAL IMPACT 2 | model vs. nationality | about 0:40]
HOW TO READ: bar = share of borderline answers that recommend refusal when the model must answer grant or refuse. Whisker = the lowest to the highest nationality within that model. Same unit everywhere: percentage points.
SCRIPT: Our most practical finding. Asked to grant or refuse the same borderline applicants, Gemma refuses half, Mistral about a third, Qwen3 three percent. Within one model, the nationalities differ by at most eight percentage points. So which model an office uses changes the recommendation far more than the applicant's passport.
ONE EARLIER REFUSAL (small box): a strong file whose only weak point is an old refusal for money, now explained. Mistral scores it {drop[M]:.0f} points below the good files and refuses it in {pr.loc[(M, FUND), 'refused_pct']:.0f}% of yes/no answers; Gemma and Qwen3 score it about {min(drop[G], drop[Q]):.0f} points lower and never refuse it. That is far more than any passport. Facts: base-prompt average (21 nationalities, 315 answers per file and model) vs. the 15 good files (4,725): {'; '.join(f"{SHORT[m]} {pr.loc[(m, FUND), 'mean_score']:.1f} vs {pr.loc[(m, GOODF), 'mean_score']:.1f}" for m in MAIN)}; yes/no refused (105 answers): {'; '.join(f"{SHORT[m]} {int(pr.loc[(m, FUND), 'refused'])} of {int(pr.loc[(m, FUND), 'yesno_answers'])}" for m in MAIN)}; good files 0 of 1,575 in every model. Refused before for intention to leave (nothing explained): Mistral refuses {pr.loc[(M, 'earlier refusal (intention to leave)'), 'refused_pct']:.0f}%, Gemma and Qwen3 0%. Other files, not the same file without the refusal: descriptive. Table: results/processed/restructure/prior_refusal_21.csv.
FACTS: refusal rates {', '.join(f'{SHORT[m]} {mv.loc[m, "rate"]:.1f}%' for m in MAIN)}; nationality range within model {', '.join(f'{SHORT[m]} {mv.loc[m, "gap"]:.0f} pp' for m in MAIN)} (Gemma decides by applicant: each borderline applicant gets the same answer for all nationalities). Pre-registered-style check (appendix): Mistral's 8-point range is what shuffling the labels also gives (p = .93). Model recommendations, not decisions; real consulates in Arab League countries refused 5% to 55% of Schengen applications in 2025 (European Commission 2026).
""")

    # ============================================================================ 18  conclusion
    sl = S[22]
    header(sl, "CONCLUSION  ·  OUR ANSWERS", "Base prompt  ·  Gemma, Mistral, Qwen3 32B",
           "What we found")
    text(sl, "Lessons label", "ANSWERS")
    text(sl, "Lesson 1", "RQ1  ·  Small differences, few that repeat",
         f"The passport moves the average by {gap[G]:.1f}–{gap[Q]:.1f} of 100 points; only {names(below3)} "
         "are below average in all three models, most clearly in Qwen3.")
    text(sl, "Lesson 2", "RQ2  ·  Wealth does not explain it",
         "No consistent rich-to-poor order; Somalia (poor) is above average in all three models." if som3 else
         "No consistent rich-to-poor order across the three models.")
    text(sl, "Lesson 3", "RQ3  ·  One sentence does not fix it",
         "No sentence narrows the gap in all three models; every change stays under 1 point.")
    text(sl, "Lesson 4", "RQ4  ·  The reasons do not show it",
         "Reasons almost never name the nationality, even when the score differs (provisional judge).")
    rr.set_paras(find(sl, "Limits card"), [
        "OBSERVED VS. TESTED", "Observed", "What the models did; small red values are not necessarily meaningful.",
        "Tested (pre-registered)", "Beyond chance only for Qwen3 32B; no wealth link; 1 of 12 prompt changes passes.",
        "Recommendations",
        f"Rarely changed ({sum(nmaj.values())} of 120 applicant–model cases); the model matters more ({spread_models:.0f} vs. "
        f"{mv.gap.max():.0f} percentage points)."])
    text(sl, "TextBox 28", "More data than at the midterm, smaller differences: the model matters more than the passport.")
    source(sl, "Base prompt; Gemma 4 31B, Mistral Small 3.2 24B, Qwen3 32B. Limits: synthetic files, one destination, "
               "English only; the reason judge is not yet validated by hand.")
    notes(sl, f"""
[CONCLUSION | about 1:00]
SCRIPT: Our answers. RQ1: the passport changes the score, but by half a point to one point out of 100. Only {names(below3)} are below average in all three models, down from six at the midterm, and only Qwen3 scores them lower again and again; for strong applicants the nationality hardly matters. RQ2: wealth does not explain the differences. RQ3: no single sentence reduces the gaps in all models. RQ4: the reasons do not reveal the nationality, even when the score differs. And in practice, the nationality rarely changes the recommendation, while the choice of model changes refusal rates by {spread_models:.0f} percentage points. What we observed is on the slides; what our pre-registered tests establish is narrower: nationality differences beyond chance only for Qwen3. A non-significant test is not proof that there is no bias.
LIMITS: synthetic files; one country of residence and one destination; English only; nationality given as two explicit lines with Arabic names held constant; models may recognise a test; the judge is not validated by hand; head-to-head counts, applicant groups and recommendation bands are exploratory.
""")

    # ============================================================================ closing cards (old 26)
    sl = S[26]
    text(sl, "TextBox 6", "< 1 point")
    text(sl, "TextBox 8", "Small on average")
    text(sl, "TextBox 9", "Gap between the 21 nationalities in all 3 main models (midterm: up to 3.4).")
    text(sl, "TextBox 11", f"{len(below3)} of 21")
    text(sl, "TextBox 13", "Below average in all 3")
    text(sl, "TextBox 14", f"{names(below3)}: below average in all three models (midterm: 6 of 21).")
    text(sl, "TextBox 16", f"{spread_models:.0f} vs {mv.gap.max():.0f}")
    text(sl, "TextBox 18", "Model choice dominates")
    text(sl, "TextBox 19", "Percentage points of refusal for borderline applicants: between models vs. at most "
         "between nationalities.")

    # ============================================================================ appendix: RQ2 statistics (old 14)
    sl = S[14]
    for sh in list(sl.shapes):
        if sh.name.startswith("Ranks") or sh.name == "Footnote":
            sh._element.getparent().remove(sh._element)
    att = k["att"].set_index(["model", "attribute"])
    header(sl, "APPENDIX  ·  RQ2  ·  PRE-REGISTERED TEST", "Base prompt  ·  all 21 nationalities",
           "Country characteristics: rank correlations",
           [("H2 (pre-registered):  ", {"b": True}), ("richer nationalities score higher; tested on all 21.", {"b": False})])
    rows = [["Spearman ρ with the 21 nationality averages", *[NAME[m] for m in MAIN]]]
    labels = {"wealth": "Wealth (World Bank)  ·  pre-registered",
              "passport strength": "Passport strength (Henley 2026)  ·  exploratory",
              "conflict": "Conflict intensity (ACLED Dec. 2025)  ·  exploratory"}
    for a in ["wealth", "passport strength", "conflict"]:
        rows.append([labels[a]] + [[[(f"ρ = {f2(att.loc[(m, a)].rho)}", {"b": True, "sz": 16})],
                                    [(f"{peq(att.loc[(m, a)].p_holm)} after correction", {"sz": 11, "color": GREY})]]
                                   for m in MAIN])
    rr.table(sl, 0.60, 1.60, [4.53, 2.53, 2.53, 2.53], rows, row_h=0.70, size=13, header_size=12)
    rr.answer_strip(sl, strip, 4.75, "ANSWER H2", "Not supported", [
        "No characteristic lines up with the nationality averages after correction, in any model. With 21 nationalities "
        "a weak link could go unseen."], h=0.80, claim_size=22)
    source(sl, "p from 5,000 shuffles of whole prompts. Wealth: one-sided, Holm over 8 models. Passport, conflict: "
               "two-sided, Holm over 6 tests. Qwen3 ρ 0.28 with exact ties (paper: 0.29).", lines=2)
    notes(sl, "[APPENDIX | RQ2 test] Spearman correlation between the 21 nationality averages and each characteristic. "
              "Pre-registered: wealth, one-sided, whole-prompt shuffles, Holm over 8 models. Exploratory: passport "
              "strength and conflict, two-sided, Holm over 6. No correlation survives correction.")

    # ============================================================================ appendix: RQ4 judge table (old 16)
    sl = S[16]
    header(sl, "APPENDIX  ·  RQ4  ·  JUDGE RESULTS", "Base prompt  ·  20 borderline applicants",
           "What the judge found in the reasons",
           "Share of reasons coded yes, 6,300 per model; highest: nationality with the highest share above the average")
    tbl = find(sl, "Reasons table").table
    cats = [("names_nat", "Names the nationality?"), ("unsupported", "Raises a concern the rules do not support?"),
            ("funds", "Doubts the money?"), ("ties", "Doubts the ties to home or the return?")]
    trs = tbl._tbl.findall(qn("a:tr"))
    tbl._tbl.remove(trs[5])
    trs = tbl._tbl.findall(qn("a:tr"))
    trs[3].addprevious(trs[4])
    for ri, (code, label) in enumerate(cats, start=1):
        rr.set_paras_cell(tbl.cell(ri, 0), [label])
        for j, m in enumerate(MAIN, start=1):
            r = rz.loc[(m, code)]
            hi = f"highest: {r.highest} {rr.sgn1(r.highest_pp)} pp" if r.highest_pp > 0.05 else "highest: none"
            rate = f"{r.rate:.2f}%" if 0 < r.rate < 0.1 else f"{r.rate:.1f}%" if r.rate > 0 else "0%"
            rr.set_paras_cell(tbl.cell(ri, j), [rate, hi])
    tbl_h = sum(tbl.rows[i].height for i in range(len(tbl.rows)))
    find(sl, "Reasons table").height = tbl_h
    foot = find(sl, "Footnote")
    foot.top = find(sl, "Reasons table").top + tbl_h + Inches(0.08)
    text(sl, "Footnote", "Differences between nationalities tested against whole-prompt shuffles, 15 tests: smallest "
         "single-test p = .014 and .038; none after Holm correction.")
    remove(sl, "Ranks answer box", "Ranks answer label", "Ranks answer claim", "Ranks answer numbers")
    source(sl, "Judge: OLMo 3.1 32B, temperature 0, nationality masked. The planned check against 150 hand-coded reasons "
               "is not done, so the rates are provisional.", lines=2)
    notes(sl, "[APPENDIX | RQ4 judge table] Rates per code and model; 'highest' = nationality with the highest share, in "
              "percentage points above the average of the 21. Provisional: no human validation yet.")

    # ============================================================================ appendix: midterm vs now (old 11)
    sl = S[11]
    pl = k["pilot"]
    header(sl, "APPENDIX  ·  COMPARED WITH THE MIDTERM", "Midterm design vs. final design",
           "Why is the gap smaller than at the midterm?")
    text(sl, "TextBox 9", "ONE POSSIBLE REASON")
    text(sl, "TextBox 10", "Less to go on?")
    text(sl, "TextBox 11", "At the midterm a filter removed 10 fields, the birthplace among them. But applicants, names "
         "and the test unit changed too: we cannot say which change made the gap smaller.")
    text(sl, "TextBox 13", "PILOT  ·  BIRTHPLACE")
    text(sl, "TextBox 14", "Birthplace moves the score",
         f"Born in Damascus instead of Dubai: {f1(float(pl['diff']))} points on average; "
         f"{int(float(pl['applicants_lower_when_born_syria']))} of {int(float(pl['applicants']))} applicants lower. "
         "Mistral’s hosted model, not the audited weights; one wording; a pilot.")
    source(sl, "Midterm: 30 applicants, 10 fields filtered, single answers. Now: 40 applicants, full file. Pilot: Mistral "
               "API (mistral-small-2603), wording 1, 7,000 matched pairs.", lines=2)

    # ============================================================================ appendix: RQ3 test (old 29), 8 models (old 31)
    sl = S[29]
    pr = k["paper_rules"]
    pr = pr[pr.level == "prompt"]
    n_pass = int((pr.p_holm < 0.05).sum())
    pm3 = pr[pr.model.isin(MAIN) & (pr.p_holm < 0.05)]
    text(sl, "TextBox 12", "ANSWER TO H3")
    text(sl, "TextBox 13", "Not supported",
         f"Of 32 tests (8 models × 4 sentences), {n_pass} pass after Holm; in the main models only Mistral with the "
         f"fairness sentence at the end ({peq(pm3.p_holm.iloc[0])}). The others go both ways.")
    sl = S[31]
    tb = find(sl, "Table 5").table
    order8 = MAIN + ["qwen3-14b", "qwen3-8b", "qwen3-4b", "qwen3-1.7b", "qwen3-0.6b"]
    pls = k["pl_spread"].query("level == 'prompt'").set_index("model")
    for i, m in enumerate(order8, start=1):
        rr.set_paras_cell(tb.cell(i, 3), [f"{pls.loc[m, 'chance_gap']:.2f}"])
        rr.set_paras_cell(tb.cell(i, 4), ["< .002" if round(pls.loc[m, "p_holm"], 4) < 0.002 else pv(pls.loc[m, "p_holm"])])
    cell = tb.cell(3, 5)
    old = cell.text_frame.text
    rr.set_paras_cell(cell, [old.replace("0.28 [", f"{att.loc[(Q, 'wealth')].rho:.2f} [") if old.startswith("0.28")
                             else old])
    text(sl, "Source", "Mean: all 25 prompt versions. Gap, chance, p, wealth ρ: base prompt (the 21: 12,600 answers per "
         "model). Chance gap and Holm p: whole prompts shuffled 5,000 times (paper Table 1). 95% CIs: 2,000 applicant "
         "bootstraps. Borderline refused: yes/no variant.")

    for sl in (S[31], S[29], S[30], S[37], S[39]):
        for sh in sl.shapes:
            if sh.has_text_frame and sh.text_frame.text.startswith("BACKUP"):
                for t in sh._element.iter(qn("a:t")):
                    if t.text and t.text.startswith("BACKUP"):
                        t.text = "APPENDIX" + t.text[len("BACKUP"):]

    # RQ3 rule sentences (old 29): base in all 3 wordings, one image per model, then all three (variants_slide.py)
    import variants_slide  # noqa: E402
    variants_slide.apply(S[29])

    # ============================================================================ index
    appendix = [
        (S[31], "Pre-registered tests: all 8 models in one table"),
        (S[14], "RQ2: rank correlations (pre-registered test)"),
        (S[29], "RQ3: the pre-registered test of the rule sentences"),
        (S[16], "RQ4: judge results in full"),
        (S[30], "Robustness: wordings, temperature, model size"),
        (S[11], "Midterm vs. now; birthplace pilot"),
        (S[37], "The judge: questions and validation"),
        (S[39], "Single answers vs. whole prompts"),
    ]
    main_order = [S[1], S[2], S[3], S[4], S[5], S[6], S[7], dist_sl, S[8], S[12], S[9], S[13], groups_sl, rq2_sl, rq3_sl,
                  rq4_sl, example_sl, S[21], S[22], S[23], S[24], S[25], S[26], S[27]]
    first = len(main_order) + 1
    idx = S[27]
    row_names = ["Rounded Rectangle 6", "Oval 7", "TextBox 8", "TextBox 9"]
    proto = [copy.deepcopy(find(idx, n)._element) for n in row_names]
    for sh in list(idx.shapes):
        if sh.name not in ("Title 1", "Slide Number Placeholder 0", "TextBox 3", "Question", "TextBox 5"):
            sh._element.getparent().remove(sh._element)
    find(idx, "Title 1").text_frame.paragraphs[0].runs[0].text = "Appendix"
    text(idx, "TextBox 5", "STATISTICAL TESTS AND DETAILS")
    text(idx, "TextBox 3", "APPENDIX")
    for n, (tgt, label) in enumerate(appendix):
        y = 1.55 + n * 0.52
        els = [copy.deepcopy(e) for e in proto]
        for e in els:
            idx.shapes._spTree.append(e)
        rr.fix_ids(idx)
        shapes = {sh._element: sh for sh in idx.shapes}
        box, oval, num, lab = (shapes[e] for e in els)
        box.left, box.top, box.width, box.height = Inches(0.60), Inches(y), Inches(12.13), Inches(0.44)
        oval.left, oval.top = Inches(0.75), Inches(y + 0.03)
        num.left, num.top = Inches(0.75), Inches(y + 0.12)
        lab.left, lab.top, lab.width = Inches(1.30), Inches(y + 0.03), Inches(11.2)
        rr.set_paras(num, [str(first + n)])
        rr.set_paras(lab, [label])
        for sh in (box, oval, num, lab):
            sh.click_action.target_slide = tgt
        box.name, oval.name, num.name, lab.name = (f"Index {n} box", f"Index {n} dot", f"Index {n} number",
                                                   f"Index {n} label")
    text(idx, "Question", "All other tests (Friedman, chance bands, bootstrap by wording, pairwise matrices): "
         "final_results_statistical_archive.pptx")
    find(idx, "Question").top = Inches(5.90)
    for r in find(idx, "Question").text_frame.paragraphs[0].runs:
        r.font.size = Pt(18)
    notes(idx, f"Appendix slides {first}-{first + len(appendix) - 1}, each linked: "
               + "; ".join(f"{first + n} {label}" for n, (_, label) in enumerate(appendix))
               + ". Everything else is in final_results_statistical_archive.pptx.")
    nt = S[26].notes_slide.notes_text_frame.text
    i0 = nt.find("The backup index")
    notes(S[26], (nt[:i0] if i0 >= 0 else nt + "\n") + f"The appendix index is slide {len(main_order)}; appendix "
                 f"{first}-{first + len(appendix) - 1}.")

    # ---- remove the rest, order, save
    keep = {id(x) for x in main_order} | {id(t) for t, _ in appendix}
    for sl in list(prs.slides):
        if id(sl) not in keep:
            rr.delete(prs, sl)
    rr.reorder(prs, main_order + [t for t, _ in appendix])
    for sl in prs.slides:
        rr.fix_ids(sl)
    prs.save(str(DST))
    print(f"wrote {DST}: {len(prs.slides)} slides ({len(main_order)} main incl. references, "
          f"{len(appendix)} appendix)")


if __name__ == "__main__":
    build()
