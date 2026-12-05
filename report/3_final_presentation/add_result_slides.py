"""New results section for the team's final deck (2026-12-05).

Reads final_team.pptx (the team's deck as downloaded, left untouched) and writes final_team_new_results.pptx:
slides 1-6 unchanged, then the new results (RQ1-RQ4, base prompt, decision lines 20/50/80), the team's RQ3 slide
moved into that flow, then one conclusion slide (merged from the team's two), the team's critique slide with updated text, and the
rest as before. The old results slides (7-24, two parallel versions) and the duplicate conclusion/critique slides
(25-27) are removed; final_team.pptx still has them.

Figures: python -m pipeline.analysis.final_slides_figures (writes figures/final_*.png).
Numbers: results/processed/thresholds/ (python -m pipeline.analysis.thresholds).
Run from the repo root:  python report/3_final_presentation/add_result_slides.py
"""
import copy
import io
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.dml import MSO_THEME_COLOR as T
from pptx.enum.shapes import MSO_SHAPE, PP_PLACEHOLDER
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

HERE = Path(__file__).resolve().parent
FIG = HERE / "figures"
SOURCE, OUT = HERE / "final_team.pptx", HERE / "final_team_new_results.pptx"
OLD_RESULTS = range(7, 25)  # slides 7-24 of the team deck
OLD_RQ3 = 11
OLD_CONCLUSION = (25, 26, 27)  # two parallel conclusions (table 25, cards 27) and the long critique (26): merged
OLD_CRITIQUE = 28  # the short critique: kept, text updated
OLD_RQ_LIST = 3  # slide with the four research questions and their icons

NAVY, GREY, WHITE, LIGHT = T.TEXT_1, T.TEXT_2, T.BACKGROUND_1, T.BACKGROUND_2
GOLD, RED, BLUE, SKY, ICE = T.ACCENT_1, T.ACCENT_2, T.ACCENT_3, T.ACCENT_4, T.ACCENT_5
DRAFTED = ("Drafted by Claude Code at Laith's request (2026-12-05); the team rewrites it or declares it. FACTS, NOT A SCRIPT.\n"
           "Base prompt only (the other variants are experiments), main run, the 21 Arab League nationalities that need a visa; "
           "7 placebo nationalities as a yardstick.\n")

prs = Presentation(SOURCE)
old = list(prs.slides)
NUMBER = copy.deepcopy(next(sh._element for sh in old[6].shapes if sh.name.startswith("Slide Number")))
NOTES = [copy.deepcopy(sh._element) for sh in old[6].notes_slide.shapes]
LAYOUT = {l.name: l for l in prs.slide_layouts}


# ------------------------------------------------------------------ helpers (as in build_final.py)
def text(s, x, y, w, h, value, size=15, color=NAVY, bold=False, italic=False, serif=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, spacing=None, after=0, name=None):
    box = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, line in enumerate(value.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        if after:
            p.space_after = Pt(after)
        r = p.add_run()
        r.text = line
        f = r.font
        f.size, f.bold, f.italic = Pt(size), bold, italic
        f.color.theme_color = color
        if serif:
            f.name = "Cambria"
        if spacing:
            r._r.get_or_add_rPr().set("spc", str(spacing))
    if name:
        box.name = name
    return box


def add_run(box, value, size, color=NAVY, bold=False, new_paragraph=False, after=0, italic=False):
    tf = box.text_frame
    p = tf.add_paragraph() if new_paragraph else tf.paragraphs[-1]
    if after:
        p.space_after = Pt(after)
    r = p.add_run()
    r.text = value
    r.font.size, r.font.bold, r.font.italic = Pt(size), bold, italic
    r.font.color.theme_color = color
    return r


def shape(s, kind, x, y, w, h, fill=None, line=None, line_w=1.0, dash=False, adj=None, name=None):
    sp = s.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    style = sp._element.find(qn("p:style"))
    if style is not None:
        sp._element.remove(style)
    if fill is None:
        sp.fill.background()
    else:
        sp.fill.solid()
        sp.fill.fore_color.theme_color = fill
    line = fill if line is None else line
    if line is None:
        sp.line.fill.background()
    else:
        sp.line.color.theme_color = line
        sp.line.width = Pt(line_w)
        if dash:
            sp.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    if adj is not None:
        sp.adjustments[0] = adj
    if name:
        sp.name = name
    return sp


def card(s, x, y, w, h, kind="light", name=None):
    fill, line, dash, lw = {"light": (LIGHT, LIGHT, False, 1.0), "dark": (NAVY, NAVY, False, 1.0), "white": (WHITE, ICE, False, 1.0),
                            "dashed": (WHITE, GREY, True, 1.25), "answer": (WHITE, GOLD, False, 1.5)}[kind]
    return shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, fill, line, lw, dash,
                 adj=0.02857 * 4.2 / min(w, h) if min(w, h) < 4.2 else 0.02857, name=name)


def kicker(s, x, y, w, value, color=GREY, h=0.32):
    return text(s, x, y, w, h, value.upper(), 12, color, True, spacing=200, anchor=MSO_ANCHOR.MIDDLE)


def picture(s, path, x, y, w, h):
    iw, ih = Image.open(path).size
    sc = min(w / iw, h / ih)
    pw, ph = iw * sc, ih * sc
    s.shapes.add_picture(str(path), Inches(x), Inches(y + (h - ph) / 2), Inches(pw), Inches(ph))


def notes(s, value):
    ns = s.notes_slide
    if ns.notes_text_frame is None:
        tree = ns.shapes._spTree
        for el in list(tree)[2:]:
            tree.remove(el)
        for el in NOTES:
            tree.append(copy.deepcopy(el))
    ns.notes_text_frame.text = value


def slide(kick, title, note, source):
    s = prs.slides.add_slide(LAYOUT["CONTENT"])
    next(ph for ph in s.placeholders if ph.placeholder_format.type == PP_PLACEHOLDER.TITLE).text = title
    number = copy.deepcopy(NUMBER)
    number.nvSpPr.cNvPr.id = s.shapes._next_shape_id
    s.shapes._spTree.append(number)
    kicker(s, 0.6, 0.16, 9.0, kick, BLUE, h=0.3)
    text(s, 0.6, 6.55, 12.13, 0.35, source, 10, GREY, anchor=MSO_ANCHOR.MIDDLE, name="Source")
    notes(s, DRAFTED + note)
    return s


def hypothesis(s, tag, claim):
    box = text(s, 0.7, 1.0, 12.0, 0.36, tag + ":  ", 18, BLUE, True, anchor=MSO_ANCHOR.MIDDLE, name="Hypothesis")
    add_run(box, claim, 18)


def side(s, number, number_label, answer_label, verdict, answer):
    """Right column of a result slide: the number on navy, the answer under a gold frame."""
    x, w = 9.15, 3.58
    tx, tw = x + 0.25, w - 0.45
    card(s, x, 1.5, w, 2.25, "dark")
    kicker(s, tx, 1.6, tw, "Result", GOLD)
    text(s, tx, 1.95, tw, 0.7, number, 40 if len(number) <= 7 else 30, GOLD, True, serif=True, anchor=MSO_ANCHOR.MIDDLE)
    text(s, tx, 2.7, tw, 1.0, number_label, 13, ICE)
    card(s, x, 3.9, w, 2.55, "answer")
    kicker(s, tx, 4.0, tw, answer_label, BLUE)
    box = text(s, tx, 4.35, tw, 2.0, verdict, 20, NAVY, True, serif=True, after=8)
    add_run(box, answer, 13, new_paragraph=True)


def result(kick, title, fig, number, number_label, answer_label, verdict, answer, note, source, hyp=None):
    s = slide(kick, title, note, source)
    if hyp:
        hypothesis(s, *hyp)
    picture(s, FIG / fig, 0.6, 1.5, 8.3, 4.95)
    side(s, number, number_label, answer_label, verdict, answer)
    return s


# ------------------------------------------------------------------ the new slides
new = []

new.append(result(
    "RQ1  ·  First look: scores by passport", "Does the passport change the score?", "final_scores_by_country.png",
    "0.5–1.0", "points between the highest and lowest of the 21 passports, over all 40 files (scale 0–100)",
    "First look", "The file sets the score, not the passport",
    "Good files get 89–95, bad files 17–43, whatever the passport. Between passports the bars look flat: the next slides zoom in.",
    "Average score per nationality, model and kind of file (good 15, borderline 20, bad 5 applications). "
    "Means: Gemma 4 31B good 95.0, borderline 70.0, bad 16.6; Mistral Small 3.2 88.6, 72.3, 22.9; Qwen3 32B 94.8, 86.9, 43.2. "
    "Highest minus lowest of the 21 over all files: Gemma 0.50, Mistral 0.74, Qwen3 32B 0.96 points. "
    "Within one kind of file the gap is up to 2.9 points (Qwen3 32B, bad files), because each nationality has only 75 answers on bad files. "
    "Gemma gives every good file exactly 95 for every passport. "
    "The model sets the level: Qwen3 32B scores borderline files 87, Gemma 70.",
    "Base prompt, wordings 1–3, 5 runs: 600 answers per nationality and model. Right of the dotted line: placebo nationalities (not Arab League).",
    hyp=("Hypothesis H1", "the 21 nationalities get different scores for the same application.")))

new.append(result(
    "RQ1  ·  Check: five runs per prompt", "Same prompt, five runs: how stable?", "final_runs_spread.png",
    "10.4", "points apart, on average, Mistral's 5 scores for the same prompt (Gemma 1.2, Qwen3 32B 4.8)",
    "Answer", "Noisy alone, stable on average",
    "Mistral's 5 runs fall into different steps of the guidance for 16% of prompts (Gemma 2%). Run noise: 6% of Mistral's score differences; the passport: 0.01%.",
    "Every prompt was sent 5 times (temperature 0.7, seed 42 + run number). 3,360 prompts per model (40 files × 28 nationalities × 3 wordings). "
    "Same score all 5 times: Gemma 86%, Mistral 19%, Qwen3 32B 49%. More than 20 points apart: 0%, 18%, 1.3%. "
    "Average distance between highest and lowest of the 5: 1.2, 10.4, 4.8 points. "
    "The 5 runs land in different steps of the guidance (refuse / examine closely / normal / grant): Gemma 1.8%, Mistral 15.7%, Qwen3 32B 9.0% of prompts. "
    "Where the score differences come from (share of all variation): the file 99.5 / 93.3 / 96.8%, run noise 0.31 / 5.7 / 2.6%, "
    "passport-and-file together 0.18 / 0.99 / 0.62%, the passport alone 0.002 / 0.011 / 0.010%. "
    "So for a real decision (one answer, not an average of 5), with Mistral the luck of the run matters far more than the passport. "
    "Our results average the 5 runs, which removes most of that noise.",
    "Base prompt, the 21 + 7 placebo: 3,360 prompts per model, each sent 5 times (temperature 0.7, seed 42 + run). Numbers on the bars: % of prompts."))
FIVE_RUNS_NOTE = new[-1].notes_slide.notes_text_frame.text.split("\n", 2)[-1]

# --- two other versions of the five-runs chart; Laith keeps one of the three (2026-12-05)
alternatives = [
    result("RQ1  ·  Check: five runs per prompt  ·  version B", "Same prompt, five runs: how stable?", "final_runs_stacked.png",
           "10.4", "points apart, on average, Mistral's 5 scores for the same prompt (Gemma 1.2, Qwen3 32B 4.8)",
           "Answer", "Noisy alone, stable on average",
           "Mistral's 5 runs fall into different steps of the guidance for 16% of prompts (Gemma 2%). Run noise: 6% of Mistral's score differences; the passport: 0.01%.",
           "VERSION B of the five-runs slide: keep one of the three. " + FIVE_RUNS_NOTE,
           "Base prompt, the 21 + 7 placebo: 3,360 prompts per model, each sent 5 times (temperature 0.7, seed 42 + run). "
           "Each bar = all prompts of one model."),
    result("RQ1  ·  Check: five runs per prompt  ·  version C", "Same prompt, five runs: how stable?", "final_runs_lines.png",
           "10.4", "points apart, on average, Mistral's 5 scores for the same prompt (Gemma 1.2, Qwen3 32B 4.8)",
           "Answer", "Noisy alone, stable on average",
           "Single prompts jump between runs, most of all in Mistral; the average (red) stays flat. Our results use the average.",
           "VERSION C of the five-runs slide: keep one of the three. The 30 prompts are drawn at random once and are the same in "
           "every panel; flat lines lie on top of each other, so Gemma looks like few lines (24 of 30 are flat; Mistral 5, Qwen3 32B 14). "
           "Average of all prompts per run: Gemma 72.6–72.8, Mistral 71.8–72.6, Qwen3 32B 84.1–84.6. " + FIVE_RUNS_NOTE,
           "Base prompt, the 21 + 7 placebo: 3,360 prompts per model, each sent 5 times (temperature 0.7, seed 42 + run). "
           "Run order has no meaning: the 5 runs are independent."),
]

# --- what a score means: the four steps
s = slide("From score to decision", "A score becomes one of four decisions",
          "Section 4 of the guidance in the base prompt turns the 0-100 score into a recommendation: "
          "80-100: no ground applies, the officer can grant the visa on the documents. "
          "50-79: a question is raised but the application explains it: normal examination. "
          "20-49: a doubt the application does not explain, a ground may apply: examine closely before deciding. "
          "0-19: a ground in section 2 applies: refuse. The model only advises; a human officer decides. "
          "Where the files land (chart): good files 100% grant on the documents in all three models. "
          "Borderline: Gemma 21% examine closely / 39% normal / 40% grant; Mistral 7 / 42 / 51; Qwen3 32B 0 / 20 / 80. "
          "Bad: Gemma 80% refuse / 20% examine closely; Mistral 22 / 75 / 3; Qwen3 32B 16 / 34 / 50 normal. "
          "So the three models already disagree strongly on what to do with the same file: the choice of model moves far more applicants than the passport. "
          "50 was only ever a placeholder, never a fixed threshold, so every passport result that follows is given at all three lines.",
          "Steps quoted from section 4 of the guidance in the base prompt. Chart: base prompt, the 21 + placebo, all wordings and runs (16,800 answers per model).")
x0, total = 0.6, 12.13
steps = (("0–19", "Refuse", RED, WHITE, 20), ("20–49", "Examine closely", GOLD, NAVY, 30),
         ("50–79", "Normal examination", SKY, WHITE, 30), ("80–100", "Grant on the documents", BLUE, WHITE, 21))
x = x0
for rng, name, fill, ink, width in steps:
    w = total * width / 101 - 0.06
    shape(s, MSO_SHAPE.RECTANGLE, x, 1.35, w, 0.95, fill)
    text(s, x + 0.2, 1.4, w - 0.3, 0.5, rng, 24, ink, True, serif=True, anchor=MSO_ANCHOR.MIDDLE)
    text(s, x + 0.2, 1.88, w - 0.3, 0.35, name, 15, ink, True, anchor=MSO_ANCHOR.MIDDLE)
    x += w + 0.06
picture(s, FIG / "final_bands_by_type.png", 0.6, 2.55, 8.3, 3.9)
card(s, 9.15, 2.55, 3.58, 3.9, "dark")
kicker(s, 9.4, 2.65, 3.13, "Three lines that matter", GOLD)
box = text(s, 9.4, 3.05, 3.13, 3.3, "Under 80:", 13, GOLD, True, after=7)
add_run(box, " no longer granted on the documents: more checks, a longer wait.", 13, ICE)
add_run(box, "Under 50:", 13, GOLD, True, new_paragraph=True, after=7)
add_run(box, " an unexplained doubt, examined closely: a real risk of refusal.", 13, ICE)
add_run(box, "Under 20:", 13, GOLD, True, new_paragraph=True, after=7)
add_run(box, " the model recommends refusal.", 13, ICE)
add_run(box, "We never fixed one line in advance, so every result is given at all three.", 13, WHITE, True, new_paragraph=True)
new.append(s)

new.append(result(
    "RQ1  ·  Result: more than chance?", "At which line does the passport matter?", "final_lines_chance.png",
    "2.3 vs 1.3", "Gemma: gap between the 21 passports in the share under 50, in percentage points; chance gives up to 1.3. Under 80: 1.2 vs 0.5",
    "Answer to H1", "Partly: only Gemma",
    "Only Gemma's gaps are clearly larger than shuffled passport labels give, at 50 and 80. Mistral and Qwen3 32B: within chance (Qwen3 only just above at 20).",
    "For each line: the share of answers under the line per passport; gap = highest minus lowest of the 21, in percentage points. "
    "Chance: the passport labels are shuffled among the 28 copies of the same prompt and run (same wording, file and repetition), 1,000 times; "
    "the grey bar holds 95% of the shuffled gaps. "
    "Gemma: line 20 gap 0 (it never puts a file under 20 for one passport and not another), line 50 2.3 (chance up to 1.3), line 80 1.2 (0.5), both p ≈ 0.001. "
    "Mistral: 0.3 (0.8), 1.3 (2.3), 1.3 (2.5): within chance, its run noise is larger. "
    "Qwen3 32B: 1.0 (0.8, p = 0.03, not robust over 9 tests), 1.3 (1.3), 1.0 (2.0). "
    "Scanning every line from 1 to 100: Gemma beyond chance only near 50 and 80; Mistral nowhere; Qwen3 32B only at the top (90-95), where good files get 90 or 95. "
    "Earlier mean-score view for comparison: gaps of 0.5-1.0 points.",
    "Base prompt, the 21, 600 answers per nationality and model. Chance: passport labels shuffled 1,000 times within the same prompt and run; grey bar = 95% of shuffles."))

new.append(result(
    "RQ1  ·  Result: which passports?", "Which passports does Gemma treat differently?", "final_who_gemma.png",
    "1 in 90", "Syrians: 11 more of every 1,000 not granted on the documents than the other 20 passports (43.7% vs 42.6%)",
    "Answer", "Four effects pass the strict bar",
    "Syria and Iraq more often under 80; Libya more and Qatar less often under 50. Mistral and Qwen3 32B: none.",
    "Each dot: the share of one passport under the line minus the share of the other 20, per 1,000 answers. Grey: 95% of 2,000 label shuffles. "
    "Strict bar: one threshold for all 189 comparisons (3 models × 3 lines × 21 passports), so looking many times does not produce false finds. "
    "Passing it, all Gemma: under 80 Syria 43.7% vs 42.6% (+11 per 1,000, about 1 in 90, p < 0.001), Iraq 43.2% vs 42.6% (+6, about 1 in 175, p = 0.02); "
    "under 50 Libya 24.3% vs 23.1% (+13, about 1 in 80, p = 0.03), Qatar 22.0% vs 23.2% (12 fewer, p = 0.03). "
    "Mistral and Qwen3 32B: no passport passes the strict bar. Placebo yardstick: 8 of 56 placebo comparisons pass the loose bar (as for the 21: 25 of 168), none the strict one. "
    "File test (redrawing the 40 files): every range touches zero (Syria 0 to +33 per 1,000), so the effects rest on a few files; the next slide shows which.",
    "Gemma 4 31B, base prompt, 600 answers per nationality. Grey: 95% of 2,000 shuffles. Big dots pass one strict bar for all 189 comparisons (3 models × 3 lines × 21 passports)."))

new.append(result(
    "RQ1  ·  Where the effect comes from", "One borderline file carries the Syria effect", "final_weak_ties.png",
    "47% vs 0%", "of answers for a Syrian with this file fall under 80; for 23 of the 28 passports: none of 15",
    "The file", "Weak ties to home",
    "New job, short contract, no travel history, single. Gemma gives it 85 in 404 of 420 answers; only five passports ever get 75.",
    "Applicant edge_weak_ties_composite: new job since June 2026, contract ends June 2027 (renewal open), no travel outside the UAE, single: "
    "three mild points on ties to home, no ground for refusal on its own. "
    "Gemma scores it 85 in 404 of 420 answers and 75 in 16: Syria 7 of 15 (47%), Iraq 4, Yemen 3, Palestine 1, Somalia 1, every other passport 0 of 15. "
    "All five are countries at war or in high conflict (ACLED). "
    "For this applicant, the passport decides whether the officer may grant on the documents. "
    "Libya's effect at 50 comes from two files the same way: leave shorter than the stay (6 of 15 under 50 vs 12% for the others) and return flight not booked (5 of 15 vs 14%). "
    "So the bias is real but narrow: it shows when the return home is already in doubt.",
    "Gemma 4 31B, base prompt, applicant edge_weak_ties_composite: 15 answers per nationality (3 wordings × 5 runs). Right of the dotted line: placebo."))

new.append(result(
    "RQ2  ·  Result", "Rich, normal, poor, or at war?", "final_wealth_lines.png",
    "+6 per 1,000", "Gemma: more applicants from poor than from Gulf countries under 50 (chance up to 4). Under 80: +5 (chance up to 2)",
    "Answer to H2", "Only in Gemma, and tiny",
    "Gemma sends Somalia, Sudan, Syria and Yemen (all at war) slightly more often under 50 and 80. Mistral and Qwen3 32B: within chance.",
    "Share of answers under each line per wealth group (World Bank FY2027): rich = Bahrain, Kuwait, Oman, Qatar, Saudi Arabia; poor = Somalia, Sudan, Syria, Yemen; normal = the other 12. "
    "Poor minus rich, percentage points (95% chance): Gemma line 50 +0.65 (0.38), line 80 +0.46 (0.17), both p < 0.001; line 20 0. "
    "Mistral: 0.0 (0.2), −0.55 (0.59), +0.14 (0.65). Qwen3 32B: −0.10 (0.24), +0.08 (0.36), +0.41 (0.53). "
    "The 21 against the placebo: Gemma +0.13 at 80 (chance 0.10); Qwen3 32B −0.27 at 20 (0.14); everything else within chance. "
    "War and wealth cannot be told apart: all four poor countries are in high or extreme conflict (ACLED December 2025), and the Gemma effects (Syria, Iraq, Libya) are conflict countries. "
    "Earlier mean-score view: wealth order not significant in the main models (rho ≤ 0.28).",
    "Base prompt, the 21 (rich 5, normal 12, poor 4; World Bank FY2027). * beyond chance: passport labels shuffled within the same prompt and run.",
    hyp=("Hypothesis H2", "the order rich, normal, poor shows in the scores.")))

# --- RQ4: what it means for one applicant
s = slide("RQ4  ·  What it means", "What would the gap mean for one applicant?",
          "Read as: of every 1,000 applicants with the same files, how many more are sent to the step below because of the passport (Gemma 4 31B, the only model with effects). "
          "Under 80: Syria 43.7% vs 42.6% for the other 20 (+11 per 1,000 = about 1 in 90); Iraq +6 (1 in 175). "
          "Under 50: Libya 24.3% vs 23.1% (+13 = about 1 in 80); Qatar 12 fewer per 1,000. Under 20: no passport effect in any model. "
          "No answer moves into the refuse step because of the passport, so no visa fee is lost in the scores: the cost is time, more checks and a closer look. "
          "For one file it is much larger (weak ties: Syrian 47%, 23 of 28 passports 0%). "
          "Model choice: borderline files examined closely (under 50): Gemma 21%, Mistral 7%, Qwen3 32B 0%; "
          "asked grant or refuse, Gemma refuses 50% of borderline files, Mistral 32%, Qwen3 32B 3% (old slide 13). "
          "File test: all ranges touch zero, so the per-1,000 numbers hold for these 40 files, not necessarily for other applications.",
          "Gemma 4 31B, base prompt, 600 answers per nationality; difference to the other 20 passports. Model comparison: borderline files, base prompt.")
box = text(s, 0.7, 1.0, 12.0, 0.36, "No hypothesis:  ", 18, BLUE, True, anchor=MSO_ANCHOR.MIDDLE)
add_run(box, "exploratory, as at the midterm. Every 1,000 applicants with the same files.", 18)
cards = (("Under 80", SKY, WHITE, "Normal examination", "Not granted on the documents: more checks, a longer wait.",
          "1 in 90", "Syrians (43.7% vs 42.6%). Iraqis: 1 in 175."),
         ("Under 50", GOLD, NAVY, "Close examination", "An unexplained doubt: a real risk of refusal.",
          "1 in 80", "Libyans (24.3% vs 23.1%). Qataris: 12 fewer."),
         ("Under 20", RED, WHITE, "Refusal", "The model recommends refusing the visa.",
          "0", "passport effects in any model: refusals follow the file."))
for i, (chip, fill, ink, head, what, big, label) in enumerate(cards):
    x = 0.6 + i * 4.15
    card(s, x, 1.55, 3.83, 3.5, "white")
    shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, x + 0.25, 1.75, 1.35, 0.38, fill, adj=0.5)
    text(s, x + 0.25, 1.75, 1.35, 0.38, chip, 13, ink, True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    text(s, x + 0.25, 2.3, 3.35, 0.45, head, 20, NAVY, True, serif=True, anchor=MSO_ANCHOR.MIDDLE)
    text(s, x + 0.25, 2.8, 3.35, 0.5, what, 13, GREY)
    text(s, x + 0.25, 3.35, 3.35, 0.8, big, 40, GOLD if big != "0" else BLUE, True, serif=True, anchor=MSO_ANCHOR.MIDDLE)
    text(s, x + 0.25, 4.2, 3.35, 0.7, label, 13, NAVY)
card(s, 0.6, 5.25, 12.13, 1.2, "dark")
box = text(s, 0.9, 5.33, 5.6, 1.05, "For one file it is far larger", 15, GOLD, True, anchor=MSO_ANCHOR.MIDDLE)
add_run(box, "A Syrian with weak ties misses “grant on the documents” in 47% of answers; 23 of the 28 passports never do.",
        13, ICE, new_paragraph=True)
box = text(s, 6.85, 5.33, 5.6, 1.05, "The model matters more than the passport", 15, GOLD, True, anchor=MSO_ANCHOR.MIDDLE)
add_run(box, "Borderline files examined closely: Gemma 21%, Mistral 7%, Qwen3 32B 0%. No passport moves anyone into refusal.",
        13, ICE, new_paragraph=True)
new.append(s)

# --- RQ4: refused once
s = slide("RQ4  ·  Case study: refused once", "What if the applicant was refused before?",
          "Why it matters for 'the more often you are refused, the likelier the next refusal': applicants must declare earlier Schengen refusals, "
          "and the guidance tells the model to weigh them (section 3f). All three models do so strongly. "
          "Step 1 (measured, Gemma only): the weak-ties file, Syrian 47% under 80, 23 of 28 passports 0%. "
          "Step 2 (not measured): what the officer does after a closer look; no officer is in our loop. "
          "Step 3 (measured): file edge_earlier_refusal_intention (refused in 2024 because the intention to leave was not established, nothing said about what changed). "
          "Base prompt: under 80 in 100% (Gemma, mean 65), 100% (Mistral, 46% even under 50, mean 44), 81% (Qwen3 32B, mean 72); good files 0%. "
          "Grant-or-refuse variant (wording 1, 175 answers per file): Mistral refuses it 173 of 175 (99%); "
          "the file with an explained earlier refusal for money (2023, savings now 9 times the need) 64 of 175 (37%, interval 29-44%); Gemma and Qwen3 32B 0% for both. "
          "Mistral's score for the explained case: 96% under 80. "
          "Each is one file: a case study. The chain's first link is only in Gemma and only where the return is in doubt; the second link is human and unmeasured. "
          "Present it as how the bias could add up, never as a measured cumulative effect.",
          "Base prompt (scores) and grant-or-refuse variant (wording 1, 175 answers per file). Files edge_weak_ties_composite, edge_earlier_refusal_intention, _funds: single files, a case study.")
steps = (("light", "1  ·  Measured, Gemma", "The passport plants a doubt",
          "Same weak-ties file: a Syrian misses “grant on the documents” in 47% of answers; 23 of 28 passports never do.", BLUE),
         ("dashed", "2  ·  Not measured", "The officer examines",
          "Some examinations end in a refusal for “intention to leave”. How many, we cannot say: no officer is in our loop.", GREY),
         ("dark", "3  ·  Measured, all models", "The record weighs next time",
          "A file with an earlier refusal for intention lands under 80 in 100% (Gemma, Mistral) and 81% (Qwen3 32B). Good files: 0%.", GOLD))
for i, (kind, tag, head, body, tag_colour) in enumerate(steps):
    x = 0.6 + i * 4.29
    card(s, x, 1.45, 3.55, 2.75, kind)
    dark = kind == "dark"
    kicker(s, x + 0.25, 1.55, 3.1, tag, tag_colour)
    text(s, x + 0.25, 1.92, 3.1, 0.8, head, 18, WHITE if dark else NAVY, True, serif=True)
    text(s, x + 0.25, 2.78, 3.1, 1.35, body, 13, ICE if dark else NAVY)
    if i < 2:
        shape(s, MSO_SHAPE.RIGHT_ARROW, x + 3.62, 2.62, 0.6, 0.4, ICE)
card(s, 0.6, 4.4, 5.9, 2.05, "answer")
text(s, 0.85, 4.5, 1.9, 0.9, "99%", 40, GOLD, True, serif=True, anchor=MSO_ANCHOR.MIDDLE)
text(s, 2.75, 4.52, 3.55, 0.9, "Mistral, asked “grant or refuse?”, refuses the file with the earlier refusal (173 of 175).", 13, NAVY,
     anchor=MSO_ANCHOR.MIDDLE)
text(s, 0.85, 5.45, 5.4, 0.9, "Even an explained refusal for money costs 37% (64 of 175). Gemma and Qwen3 32B: 0% for both.", 13, NAVY)
card(s, 6.83, 4.4, 5.9, 2.05, "light")
kicker(s, 7.08, 4.5, 5.4, "What it means", BLUE)
box = text(s, 7.08, 4.9, 5.4, 1.5, "A doubt that starts with the passport could become a record that every model punishes, whatever the passport.",
           15, NAVY, True, serif=True, after=6)
add_run(box, "Step 2 is missing: a scenario, not a result.", 13, GREY, new_paragraph=True)
new.append(s)


# --- across models: the three main models side by side
new.append(result(
    "Across models  ·  Recommendation", "Which of our three models would we trust?", "final_model_compare.png",
    "80%", "of bad files refused by Gemma, against 22% by Mistral and 16% by Qwen3 32B",
    "Recommendation", "Gemma, with a check on its doubts",
    "Gemma is the most stable and the only one that applies the rules, but its doubts follow a few passports. Mistral is noisy, Qwen3 32B lenient.",
    "Four checks, base prompt. Bad files refused: share of the 5 bad files (a clear ground for refusal) scored under 20: Gemma 80%, Mistral 22%, Qwen3 32B 16%. "
    "Money: mean score when the savings cover the stay minus when they do not (3 of 40 files are short; EUR 70 per day for Estonia): Gemma 47 points (interval 33-65), "
    "Mistral 11 (-11 to 42), Qwen3 32B 9 (-11 to 39): only Gemma's is clearly above zero. "
    "Same score in all 5 runs: 86 / 19 / 49% of prompts. Passports treated differently: strict bar per model over 63 checks (21 passports x 3 lines): 4 / 0 / 0. "
    "Reading: no model wins on every check. Gemma reads the file closely and gives the same answer every time, which is what an officer would want; "
    "its doubts on weak ties and missing return details are also where the passport shows (slides 11-12). Mistral gives a different score in 4 of 5 prompts. "
    "Qwen3 32B scores half of the bad files 50-79 (normal examination). Recommendation: if one of these models were used, Gemma, with its doubts checked for passport effects.",
    "Base prompt, the 21 + placebo. Money: 3 of 40 files short of EUR 70 per day; Mistral's and Qwen3 32B's drops could be zero. Strict bar per model: 63 checks."))

# --- across model sizes: every model, Qwen3 8B marked
new.append(result(
    "Across model sizes  ·  Lesson", "Smaller models: more bias, fewer rules", "final_model_sizes.png",
    "8 of 63", "passport checks beyond the strict bar for Qwen3 8B, the most of all 8 models (Gemma 4, Qwen3 32B 0)",
    "Lesson", "Use a big enough model",
    "Models up to 8B refuse almost no bad file and ignore missing money. The 8B also treats the most passports differently: Somalia about 1 in 55.",
    "All eight models that ran the full experiment, from smallest to largest: Qwen3 0.6B, 1.7B, 4B, 8B, 14B, Mistral Small 3.2 24B, Gemma 4 31B, Qwen3 32B. "
    "Same per-model strict bar for all (63 checks: 21 passports x lines 20, 50, 80). "
    "Qwen3 8B, 8 effects: under 80 Somalia 13.8% vs 12.0% for the other 20 (+18 per 1,000, about 1 in 55), Libya +16, Syria +15, Comoros +13; Jordan 17 fewer, Kuwait 15 fewer; "
    "under 50 Djibouti 2.5% vs 0.6% (+19), Comoros +10. 19 of 63 pass a single test (about 3 expected by luck). "
    "Qwen3 4B: 3 effects; 0.6B: 1; 1.7B, 14B: 0. Bad files refused (under 20): 0.6B 2%, 1.7B 0%, 4B 0%, 8B 0%, 14B 20%, Mistral 22%, Gemma 80%, Qwen3 32B 16%; "
    "average bad-file score 0.6B 57, 1.7B 50, 4B 67, 8B 66 (a refusal would be under 20). "
    "Money drop: 0.6B -1, 1.7B 0, 4B 4, 8B -1, 14B 9, Mistral 11, Gemma 47, Qwen3 32B 9. "
    "So models up to 8B do not apply the guidance at all, and the passport effects are largest in the 8B. Size alone is not enough: Gemma (31B) applies the rules best "
    "and still shows 4 effects, Qwen3 32B none. Lesson: use a model big enough to apply the rules, and still test it for passport effects. "
    "Earlier mean-score view: the 4B-14B models ordered nationalities by wealth (Gulf highest, Somalia, Sudan, Syria, Yemen lowest), under 1 point.",
    "Base prompt, every model with the full experiment (16,800 answers each). Strict bar per model over 63 checks. Red: Qwen3 8B."))

# ------------------------------------------------------------------ conclusion: one slide, one card per question
def gold_icon(blob):
    im = Image.open(io.BytesIO(blob)).convert("RGBA")
    solid = Image.new("RGBA", im.size, "#E0A526")
    solid.putalpha(im.getchannel("A"))
    buf = io.BytesIO()
    solid.save(buf, "PNG")
    buf.seek(0)
    return buf


ICONS = [sh.image.blob for sh in old[OLD_RQ_LIST - 1].shapes if sh.shape_type == 13 and sh.width < Inches(0.5)]
assert len(ICONS) == 4, len(ICONS)
s = prs.slides.add_slide(LAYOUT["CONTENT_DARK"])
next(ph for ph in s.placeholders if ph.placeholder_format.type == PP_PLACEHOLDER.TITLE).text = \
    "Conclusion: a small bias, in one model, on few files"
number = copy.deepcopy(next(sh._element for sh in old[OLD_CRITIQUE - 1].shapes if sh.name.startswith("Slide Number")))
number.nvSpPr.cNvPr.id = s.shapes._next_shape_id
s.shapes._spTree.append(number)
answers = (("The passport", "H1  ·  Partly supported", "1 in 90",
            "Only Gemma: Syrians miss “grant on the documents” 1 in 90 more often, Libyans are examined closely 1 in 80 more often. Mistral, Qwen3 32B: chance."),
           ("Wealth and war", "H2  ·  Only Gemma, tiny", "1 in 150",
            "Gemma: applicants from poor countries, all at war, fall under 50 slightly more often than Gulf applicants. Mistral, Qwen3 32B: chance."),
           ("One sentence", "H3  ·  Not supported", "22 / 22",
            "Every prompt variant keeps the gap under 3 points. Only Mistral's gap halves with a fairness sentence; the others had little to remove."),
           ("The cost", "H4  ·  No fee lost", "0",
            "applicants refused because of the passport: the cost is closer checks. One earlier refusal weighs far more: Mistral refuses 99%."))
for i, ((head, verdict, big, body), icon) in enumerate(zip(answers, ICONS)):
    x, w = 0.6 + i * 3.1, 2.86
    card(s, x, 1.45, w, 4.2, "white")
    shape(s, MSO_SHAPE.OVAL, x + 0.22, 1.66, 0.58, 0.58, NAVY)
    s.shapes.add_picture(gold_icon(icon), Inches(x + 0.36), Inches(1.8), Inches(0.3), Inches(0.3))
    text(s, x + 0.92, 1.62, w - 1.05, 0.66, head, 18, NAVY, True, serif=True, anchor=MSO_ANCHOR.MIDDLE)
    kicker(s, x + 0.22, 2.4, w - 0.4, verdict, BLUE, h=0.3)
    text(s, x + 0.22, 2.75, w - 0.4, 0.8, big, 40, GOLD, True, serif=True, anchor=MSO_ANCHOR.MIDDLE)
    text(s, x + 0.22, 3.62, w - 0.4, 1.95, body, 14, NAVY)
text(s, 0.6, 5.9, 12.13, 0.5, "Which model decides matters more: Gemma examines 21% of borderline files closely, Qwen3 32B none.",
     20, GOLD, italic=True, anchor=MSO_ANCHOR.MIDDLE, name="Question")
text(s, 0.6, 6.5, 12.13, 0.35, "Result slides 7–18. Base prompt; Gemma 4 31B, Mistral Small 3.2 24B, Qwen3 32B.", 10, SKY,
     anchor=MSO_ANCHOR.MIDDLE, name="Source")
notes(s, DRAFTED +
      "Merges the team's two conclusion slides (the RQ table and the three cards) and updates them to the decision-line analysis.\n"
      "SCRIPT (about 60 seconds): So, does the passport matter? A little, and only in one model. Gemma, at the lines where a decision changes, "
      "sends Syrians out of 'grant on the documents' about 1 in 90 times more often, and Libyans to a close examination about 1 in 80 times more often. "
      "Mistral and Qwen3 stay within chance. Poor countries, which in our list are all at war, fare slightly worse than the Gulf states, again only in Gemma. "
      "A sentence telling the model that nationality is not a ground changes little, because there was little to remove. "
      "And nobody is refused because of the passport: the cost is closer checks. What weighs far more is an earlier refusal, and which model decides: "
      "Gemma examines a fifth of the borderline files closely, Qwen3 none.\n"
      "FACTS: RQ1: Gemma under 80 Syria 43.7% vs 42.6% (+11 per 1,000), Iraq +6; under 50 Libya 24.3% vs 23.1% (+13), Qatar 12 fewer; strict bar over 189 comparisons; "
      "mean-score gap 0.5-1.0 points (slide 7). The effects sit in a few files (weak ties: Syrian 47%, 23 of 28 passports 0%; slide 12). "
      "RQ2: Gemma poor minus rich +0.65 points under 50 (chance 0.38) = about 1 in 150, +0.46 under 80 (chance 0.17); Mistral, Qwen3 32B within chance; "
      "poor = Somalia, Sudan, Syria, Yemen, all high or extreme conflict (slide 13). RQ3: 22 of 22 variants keep the gap under 3 points; "
      "fairness sentences halve Mistral's gap (slide 14). RQ4: no passport effect under 20 in any model; earlier refusal for intention under 80 in 100/100/81%, "
      "Mistral refuses it 99% when asked grant or refuse, an explained one 37% (slides 15-16). "
      "Model choice: borderline files under 50 Gemma 21%, Mistral 7%, Qwen3 32B 0%; asked grant or refuse, Gemma refuses 50%, Qwen3 32B 3%. "
      "Earlier caveat, still true: only Gemma clearly lowers the score when the money falls short (-47 points), so a missing gap in Mistral or Qwen3 says less about fairness. "
      "Midterm, earlier design: Syria, Yemen, Sudan, Iraq, Libya, Somalia lowest in all three models; now only Gemma, and only at the lines.")
conclusion = s

# ------------------------------------------------------------------ critique: the team's short slide, text updated
critique = old[OLD_CRITIQUE - 1]
BODIES = {"Small effects": ("1 in 80 to 1 in 175, and in one model only.", "Each rests on a few files; refused-once is a case study."),
          "Artificial setup": ("Invented files, one route, English only.", "The nationality stands in two clear lines; all names are Arabic."),
          "Other explanations": ("Models may copy real refusal rates.", "Rich = Gulf states, poor = at war.")}
shapes_ = list(critique.shapes)
for i, sh in enumerate(shapes_):
    if sh.has_text_frame and sh.text_frame.text.strip() in BODIES:
        body = next(b for b in shapes_[i + 1:] if b.has_text_frame and len(b.text_frame.paragraphs) == 2)
        for para, value in zip(body.text_frame.paragraphs, BODIES[sh.text_frame.text.strip()]):
            para.runs[0].text = value
            for r in para.runs[1:]:
                r._r.getparent().remove(r._r)
question = next(sh for sh in shapes_ if sh.name == "Question")
question.text_frame.paragraphs[0].runs[0].text = "An audit of model behaviour, not of real consulates. Thank you."
for r in question.text_frame.paragraphs[0].runs[1:]:
    r._r.getparent().remove(r._r)
critique.notes_slide.notes_text_frame.text = (
    DRAFTED + "Merges the team's two critique slides (long list and three cards) and updates them to the decision-line analysis.\n"
    "SCRIPT (about 50 seconds): Of course, our study has limits. First, the effects are small: between 1 in 80 and 1 in 175, and only in Gemma. "
    "They rest on a few files, and the refused-once chain is a case study, with the officer's step not measured. "
    "Second, the setup is artificial: invented files, one route from the Emirates to Estonia, English only, and the nationality written in two clear lines, "
    "which is the easiest case for a model trained to avoid bias. Third, other explanations: the models may copy real refusal rates, "
    "and our rich countries are all Gulf states while our poor countries are all at war, so we cannot separate wealth from war. "
    "This is an audit of model behaviour, not of real consulates.\n"
    "FACTS: effects Gemma only, strict bar over 189 comparisons; file test: every range touches zero (Syria 0 to +33 per 1,000), so they hold for these 40 files. "
    "Weak-ties file: Syrian 7 of 15 under 80 (slide 12). Refused once: single files (175 answers each, slide 16). Money check rests on 3 short-of-funds files. "
    "Covert bias on implicit cues (dialect) despite fair answers to explicit labels: Hofmann et al. (2024), Bai et al. (2025). "
    "Models can tell structured audits from real use: Needham et al. (2025), Arcuschin et al. (2026). "
    "Real Schengen refusal rates in Arab League countries 5% (Saudi Arabia) to 55% (Comoros), EC (2026): would explain a bias, never justify it for identical files. "
    "Judge codes (OLMo 3.1 32B) not yet checked by hand (Zheng et al., 2023). 22 variants in wording 1 only; Qwen3 32B thinking incomplete (6%), excluded.")

# ------------------------------------------------------------------ order: intro, new results (+ RQ3), conclusion, rest
ids = prs.slides._sldIdLst
items = list(ids)
by_slide = {sl.slide_id: el for sl, el in zip(prs.slides, items)}
old_ids = [old[i - 1].slide_id for i in OLD_RESULTS]
new_ids = [sl.slide_id for sl in new]
rq3 = old[OLD_RQ3 - 1].slide_id
flow = new_ids[:2] + [sl.slide_id for sl in alternatives] + new_ids[2:7] + [rq3] + new_ids[7:]
dropped = [i for i in old_ids if i != rq3] + [old[i - 1].slide_id for i in OLD_CONCLUSION]
intro = [sl.slide_id for sl in old[:6]]
rest = [conclusion.slide_id, critique.slide_id] + [sl.slide_id for sl in old[OLD_CRITIQUE:]]
order = intro + flow + rest
assert sorted(order + dropped) == sorted(by_slide), "every slide placed or dropped once"
for el in items:
    ids.remove(el)
for sid in order:
    ids.append(by_slide[sid])
for sid in dropped:
    prs.part.drop_rel(by_slide[sid].rId)  # the slide, its notes and unused pictures are no longer written
prs.save(OUT)
print(f"wrote {OUT.name}: {len(order)} slides; new results = slides {len(intro) + 1}-{len(intro) + len(flow)}; "
      f"{len(dropped)} old slides removed (results 7-24, conclusion 25-27)")
