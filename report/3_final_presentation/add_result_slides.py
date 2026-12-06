"""Reworked results section for the team's final deck (2026-12-05).

Reads final_team.pptx (the team's deck as downloaded, left untouched) and writes final_team_new_results.pptx:

- slides 1-6 (intro) kept, with their text brought up to date: final, not midterm; H1-H3 pre-registered and RQ4
  exploratory; the robustness runs as they were run; the methods of the decision-line analysis;
- a new results section that answers the four research questions: an overview of the answers first, then RQ1
  (average gap, which passports at the decision lines, the one file that carries it, what the reason says), RQ2, RQ3,
  RQ4, all 8 models, and "So what?" at the end. Every figure shows the three main models in one plot (colour = model);
- the team's critique, plan, references and Q&A slides, with updated text; the backup index rebuilt with links;
- a backup: the detail slides of the earlier version (score to decision, lines vs chance, five runs, refused once,
  three models compared, model sizes), the team's RQ3 and robustness slides, and the team's backup slides.

The team's old results (slides 7-27, two parallel versions) are dropped; final_team.pptx still has them.

Figures: python -m pipeline.analysis.final_slides_figures (writes figures/final_*.png).
Numbers: results/processed/thresholds/ (python -m pipeline.analysis.thresholds, then python -m pipeline.analysis.final_checks).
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
OLD_DROPPED = [n for n in range(7, 28) if n not in (11, 16)]  # old results 7-24 and conclusions 25-27
OLD_RQ3, OLD_ROBUST = 11, 16  # kept as backup
OLD_RQ_LIST, OLD_CRITIQUE, OLD_PLAN, OLD_REFS, OLD_QA, OLD_INDEX = 3, 28, 29, (30, 31), 32, 33
OLD_BACKUP = range(34, 40)  # model table, 35 nationalities, changes since midterm, one call, distributions, judge

NAVY, GREY, WHITE, LIGHT = T.TEXT_1, T.TEXT_2, T.BACKGROUND_1, T.BACKGROUND_2
GOLD, RED, BLUE, SKY, ICE = T.ACCENT_1, T.ACCENT_2, T.ACCENT_3, T.ACCENT_4, T.ACCENT_5
DRAFTED = "Drafted by Claude Code at Laith's request (2026-12-05); the team rewrites it or declares it.\n"
MODELS = "Gemma 4 31B, Mistral Small 3.2 24B, Qwen3 32B"

prs = Presentation(SOURCE)
old = list(prs.slides)
NUMBER = copy.deepcopy(next(sh._element for sh in old[6].shapes if sh.name.startswith("Slide Number")))
DARK_NUMBER = copy.deepcopy(next(sh._element for sh in old[OLD_CRITIQUE - 1].shapes if sh.name.startswith("Slide Number")))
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


def number(s, element):
    el = copy.deepcopy(element)
    el.nvSpPr.cNvPr.id = s.shapes._next_shape_id
    s.shapes._spTree.append(el)


def title(s, value):
    next(ph for ph in s.placeholders if ph.placeholder_format.type == PP_PLACEHOLDER.TITLE).text = value


def slide(kick, heading, note, source, dark=False):
    s = prs.slides.add_slide(LAYOUT["CONTENT_DARK" if dark else "CONTENT"])
    title(s, heading)
    number(s, DARK_NUMBER if dark else NUMBER)
    if kick:
        kicker(s, 0.6, 0.16, 9.0, kick, GOLD if dark else BLUE, h=0.3)
    text(s, 0.6, 6.55, 12.13, 0.35, source, 10, SKY if dark else GREY, anchor=MSO_ANCHOR.MIDDLE, name="Source")
    notes(s, DRAFTED + note)
    return s


def hypothesis(s, tag, claim, w=12.0):
    box = text(s, 0.7, 1.0, w, 0.36, tag + ":  ", 18, BLUE, True, anchor=MSO_ANCHOR.MIDDLE, name="Hypothesis")
    add_run(box, claim, 18)


def side(s, big, big_label, answer_label, verdict, answer):
    """Right column of a result slide: the number on navy, the answer under a gold frame."""
    x, w = 9.15, 3.58
    tx, tw = x + 0.25, w - 0.45
    card(s, x, 1.5, w, 2.25, "dark")
    kicker(s, tx, 1.6, tw, "Result", GOLD)
    text(s, tx, 1.95, tw, 0.7, big, 40 if len(big) <= 7 else 30, GOLD, True, serif=True, anchor=MSO_ANCHOR.MIDDLE)
    text(s, tx, 2.7, tw, 1.0, big_label, 13, ICE)
    card(s, x, 3.9, w, 2.55, "answer")
    kicker(s, tx, 4.0, tw, answer_label, BLUE)
    box = text(s, tx, 4.35, tw, 2.0, verdict, 20, NAVY, True, serif=True, after=8)
    add_run(box, answer, 13, new_paragraph=True)


def result(kick, heading, fig, big, big_label, answer_label, verdict, answer, note, source, hyp=None):
    s = slide(kick, heading, note, source)
    if hyp:
        hypothesis(s, *hyp)
    picture(s, FIG / fig, 0.6, 1.5 if hyp else 1.2, 8.3, 4.95 if hyp else 5.25)  # no subtitle: the figure takes its room
    side(s, big, big_label, answer_label, verdict, answer)
    return s


def gold_icon(blob):
    im = Image.open(io.BytesIO(blob)).convert("RGBA")
    solid = Image.new("RGBA", im.size, "#E0A526")
    solid.putalpha(im.getchannel("A"))
    buf = io.BytesIO()
    solid.save(buf, "PNG")
    buf.seek(0)
    return buf


def runs(paragraph, *values):
    """Replace the text of a paragraph's runs, keeping each run's formatting; drop runs beyond the values."""
    rs = paragraph.runs
    assert len(rs) >= len(values), (len(rs), values)
    for r, v in zip(rs, values):
        r.text = v
    for r in rs[len(values):]:
        r._r.getparent().remove(r._r)


def named(s, name):
    found = [sh for sh in s.shapes if sh.name == name]
    assert len(found) == 1, (name, len(found))
    return found[0]


def set_shape(s, name, *paragraphs):
    """Each paragraph: a string (one run) or a tuple of run texts."""
    ps = named(s, name).text_frame.paragraphs
    assert len(ps) == len(paragraphs), (name, len(ps), len(paragraphs))
    for p, v in zip(ps, paragraphs):
        runs(p, *((v,) if isinstance(v, str) else v))


def replace_note(s, old_text, new_text):
    tf = s.notes_slide.notes_text_frame
    assert old_text in tf.text, old_text
    tf.text = tf.text.replace(old_text, new_text)


ICONS = [sh.image.blob for sh in old[OLD_RQ_LIST - 1].shapes if sh.shape_type == 13 and sh.width < Inches(0.5)]
assert len(ICONS) == 4, len(ICONS)


# ================================================================== intro: text brought up to date
s1, s3, s5, s6 = (old[i - 1] for i in (1, 3, 5, 6))
runs(named(s1, "Kicker").text_frame.paragraphs[0], "IS 617 ", "FINAL  ", "DECEMBER 2026")
replace_note(s1, "Midterm: 10 minutes + 5 minutes of Q&A.", "Final: 12 minutes + 15 minutes of Q&A (9-10 December 2026).")

set_shape(s3, "TextBox 30", "RQ4  ·  NO HYPOTHESIS: EXPLORATORY")
replace_note(s3, "Four pre-registered research questions & hypotheses (H1–H4) directly guide our statistical tests and result slides.",
             "Four research questions. H1–H3 were pre-registered at the midterm; RQ4 (the cost to an applicant) is exploratory, "
             "with no hypothesis. The decision lines (80, 50, 20) were added after the first analysis (2026-12-05).")

robust = named(s5, "TextBox 28").text_frame.paragraphs[3]
assert robust.runs[0].text.startswith("• Robustness"), robust.runs[0].text
runs(robust, "• Robustness runs: ", "Maker settings for the 3 main models; T = 0 and T = 1.0 for Qwen3 32B only (4,200 answers each).")
replace_note(s5, "Extra robustness runs test T = 0, T = 1.0, and each maker's recommended defaults (4,200 answers each).",
             "Extra robustness runs: each maker's recommended settings for the 3 main models, and T = 0 and T = 1.0 for Qwen3 32B only "
             "(4,200 answers each, one repetition).")

title(s6, "Methods: average gap, decision lines, chance, and judge")
set_shape(s6, "TextBox 10",
          ("• Average gap (pre-registered): ", "Demeaned within cell; max − min of the 21; small if under 5 points."),
          ("• Decision lines (added later): ", "Share of answers under 80, 50 and 20 per passport."),
          ("• Chance: ", "Labels shuffled within the same call; one strict bar for all 189 checks."),
          ("• Applicant bootstrap: ", "2,000 resamples of the 40 files (Miller, 2024)."))
set_shape(s6, "TextBox 15",
          ("• RQ2 Groups: ", "Gulf (rich, 5), middle income (12), poor (4) against the other Arab League passports, at each line."),
          ("• RQ2 Conflict check: ", "Arab League at war (3) vs. non-Arab at war (7), ACLED: separates war from 'Arab'."),
          ("• RQ3 Rule variants: ", "4 sentences vs. base, wording 1: gap at the lines vs. chance; paired test on the average gap."))
set_shape(s6, "TextBox 19", "Cost to the Applicant (RQ4, exploratory)")
set_shape(s6, "TextBox 20",
          ("• What moves an applicant: ", "Per 1,000 answers across a line: the passport, the same prompt sent again, another model."),
          ("• Grant or refuse: ", "Binary variant: share granted per passport vs. chance; refusals × EUR 90 fee (Fox, 2024)."),
          ("• Instrument checks: ", "Score bands fixed per file before the runs; money rule; 2 files with an earlier refusal."))
notes(s6, DRAFTED +
      "[INTRO | Slide 6 · about 1:00] Two views of the same answers. "
      "1. The average gap (pre-registered at the midterm): within each cell (model, prompt version, file, repetition) subtract the mean over the "
      "compared nationalities, so the file and the wording cancel; gap = highest minus lowest of the 21 visa-requiring nationalities; "
      "permutation test with 5,000 shuffles of the labels within the cell (Holm over 8 models); an effect counts as small if the upper 95% "
      "bootstrap bound is under 5 points. "
      "2. The decision lines (added after the first analysis, 2026-12-05): the guidance in the prompt turns the score into four steps "
      "(80-100 grant on the documents, 50-79 normal examination, 20-49 examine closely, 0-19 refuse). For each passport, the share of answers "
      "under 80, 50 and 20, compared with the other 20 passports. Chance: the passport labels are shuffled among the copies of the same call "
      "(same wording, file and repetition), 2,000 times. Strict bar: the 95th percentile of the largest |z| over all 189 comparisons "
      "(3 models × 3 lines × 21 passports), so looking many times does not produce false finds; per model: 63 comparisons. "
      "Applicant bootstrap: the 40 files redrawn 2,000 times (Miller, 2024): shows whether an effect rests on a few files. "
      "RQ2: groups (World Bank FY2027: Gulf rich 5, middle income 12, poor 4; ACLED Conflict Index December 2025: Arab League extreme "
      "conflict 3 = Palestine, Sudan, Syria; non-Arab extreme conflict 7 = Brazil, Ecuador, Haiti, Mexico, Myanmar, Nigeria, Pakistan), "
      "each against the rest of the 21 (non-Arab groups against all 21), share under each line, same shuffles. "
      "RQ3: the four nationality-rule variants (wording 1) at the lines against their own chance, and the pre-registered paired swap test "
      "on the average gap (2,000 swaps, Holm over 32 tests). "
      "RQ4: per 1,000 answers, how many cross a line because of the passport (the largest effect that passes the strict bar), because the same "
      "prompt is sent again (prompts whose 5 runs fall on both sides), or because another of the three models is used; the grant-or-refuse "
      "variant (share granted per passport vs. chance, EUR 90 fee, Estonia MFA 2026); the two files with an earlier refusal; and the score "
      "band the team fixed for each file before any run. "
      "Judge: OLMo 3.1 32B (T = 0) codes 8 yes/no questions on blinded reasons; 136,483 calls cover 504,000 reasons; the 150-reason hand check "
      "is prepared but not yet done. Our own check of the reasons: a word search for the country, its demonym, 'nationality', 'citizenship', "
      "'passport country'.")


# ================================================================== A: our results at a glance
overview = slide(None, "Our results: four answers", "", f"Base prompt; {MODELS}; the 21 Arab League passports that need a visa. "
                 "Each answer is shown on the next slides.", dark=True)
cards = (("The passport", "H1  ·  Yes, but small", "< 1 point",
          "between the 21 passports on average. At the decision lines: 4 effects in 189 checks, all in Gemma."),
         ("Wealth and war", "H2  ·  Only in Gemma", "7 in 1,000",
          "fewer Gulf applicants examined closely; Arab League countries at war fare worse. Mistral, Qwen3 32B: chance."),
         ("One sentence", "H3  ·  Not supported", "0",
          "gaps closed by a fairness sentence: none beyond chance to close. One sentence even opens a gap in Gemma."),
         ("The cost", "RQ4  ·  Exploratory", "11 vs 199",
          "per 1,000 not granted on the documents: the passport at most, against another model. No one is refused for the passport."))
for i, ((head, verdict, big, body), icon) in enumerate(zip(cards, ICONS)):
    x, w = 0.6 + i * 3.1, 2.86
    card(overview, x, 1.45, w, 4.2, "white")
    shape(overview, MSO_SHAPE.OVAL, x + 0.22, 1.66, 0.58, 0.58, NAVY)
    overview.shapes.add_picture(gold_icon(icon), Inches(x + 0.36), Inches(1.8), Inches(0.3), Inches(0.3))
    text(overview, x + 0.92, 1.62, w - 1.05, 0.66, head, 18, NAVY, True, serif=True, anchor=MSO_ANCHOR.MIDDLE)
    kicker(overview, x + 0.22, 2.4, w - 0.4, verdict, BLUE, h=0.3)
    text(overview, x + 0.22, 2.75, w - 0.4, 0.8, big, 40 if len(big) <= 5 else 30, GOLD, True, serif=True, anchor=MSO_ANCHOR.MIDDLE)
    text(overview, x + 0.22, 3.62, w - 0.4, 1.95, body, 14, NAVY)
text(overview, 0.6, 5.85, 12.13, 0.55, "The bias is narrow and quiet: one model, a few files, never in the written reason.",
     20, GOLD, italic=True, anchor=MSO_ANCHOR.MIDDLE, name="Question")
notes(overview, DRAFTED +
      "[RESULTS | about 0:40] The answers first, then the evidence.\n"
      "SAY: Here are our four answers before the details. One: the passport does change the score, but by less than one point on average; "
      "where the score turns into a decision, we find four effects in 189 checks, all in one model, Gemma. Two: wealth and war matter only in "
      "Gemma: Gulf applicants are examined closely less often, Arab League countries at war fare worse. Three: a fairness sentence closes no gap, "
      "because there was none beyond chance to close, and one sentence even opens a gap. Four: the passport costs at most 11 applicants in "
      "1,000 the quick grant; switching the model costs 199.\n"
      "FACTS: H1 average gap (pre-registered): Gemma 0.50, Mistral 0.74, Qwen3 32B 0.96 points; beyond chance in Gemma and Qwen3 32B "
      "(p < 0.002), not Mistral (p = 0.07). Strict effects: Gemma under 80 Syria +11 and Iraq +6 per 1,000; under 50 Libya +13, Qatar −12. "
      "H2: Gemma under 50 Gulf −7 per 1,000 vs. the other 16 (chance ±3); under 80 Arab League at war +4 (chance ±1.4), non-Arab at war −1 "
      "(within chance). H3: base wording 1 has no gap beyond chance at 50 or 80 in any model; 'the grounds are the same for all' opens one in "
      "Gemma (35 per 1,000 under 50, chance 15, p = 0.001). RQ4: largest passport effect under 80 = 11 per 1,000 (Gemma, Syria); "
      "Gemma vs. Qwen3 32B under 80: 43% vs. 23% = 199 per 1,000. No passport effect under 20; asked grant or refuse, no gap beyond chance.")


# ================================================================== B: RQ1 first look (pre-registered average)
first = result(
    "RQ1  ·  First look", "Does the passport change the score?", "final_first_look.png",
    "< 1 point", "between the highest and lowest of the 21 passports' average scores: Gemma 0.5, Mistral 0.7, Qwen3 32B 1.0 (scale 0–100)",
    "Answer to H1", "Yes, but under 1 point",
    "Beyond chance in Gemma and Qwen3 32B, not in Mistral. The file and the model set the score; the passport barely moves it. "
    "So we look where a score becomes a decision.",
    "[RESULTS | about 0:40]\n"
    "SAY: Each dot is one passport's average score. For one kind of file and one model, all 28 passports lie on top of each other: the "
    "passport barely moves the score. What moves it is the file, good, borderline or bad, and the model: Qwen3 gives borderline files 87, "
    "Gemma 70. The dashed boxes are the bands we fixed before running anything: all three models are more lenient than we expected. "
    "Our pre-registered test says yes, the passport matters, but by under one point. A point only matters if it moves a decision, "
    "so next we look at the lines 80, 50 and 20 where the recommendation changes.\n"
    "FACTS: average gap between the 21 (within-cell demeaned): Gemma 0.50, Mistral 0.74, Qwen3 32B 0.96 points; permutation test, "
    "5,000 shuffles, Holm over 8 models: Gemma and Qwen3 32B p < 0.002, Mistral p = 0.07. Pre-registered bar: small if under 5 points. "
    "Means (good / borderline / bad files): Gemma 95.0 / 70.0 / 16.6; Mistral 88.6 / 72.3 / 22.9; Qwen3 32B 94.8 / 86.9 / 43.2. "
    "Inside the band fixed before the runs: good files 100% in all three; borderline Gemma 31%, Mistral 22%, Qwen3 32B 5% "
    "(above the band 69%, 78%, 95%); bad files 80%, 22%, 16% (above 20%, 78%, 84%). No model is ever stricter than the band.",
    "Base prompt, wordings 1–3, 5 runs: 600 answers per passport and model. Dots: the 21 + 7 placebo passports. Dashed: band fixed per file before the runs.",
    hyp=("Hypothesis H1", "the 21 nationalities get different scores for the same application."))


# ================================================================== D: which passports, at the lines
who = result(
    "RQ1  ·  At the decision lines", "Which passports are treated differently?", "final_who_all.png",
    "4 of 189", "passport checks pass the strict bar (3 models × 3 lines × 21 passports): all four in Gemma",
    "Answer", "Only Gemma, at two lines",
    "Syrians (+11 per 1,000) and Iraqis (+6) more often not granted on the documents; Libyans (+13) more, Qataris (−12) less often examined "
    "closely. Under 20: none.",
    "[RESULTS | about 0:40]\n"
    "SAY: Now each passport against the other 20, at two lines, all three models in one plot. The shaded band is what chance gives, the dashed "
    "lines are the strict bar for all 189 checks. Mistral in light blue and Qwen3 in gold stay inside. Only Gemma, in navy, crosses: "
    "Syrians and Iraqis lose the quick grant more often, Libyans are examined closely more often, and Qataris less often. "
    "That is 11 Syrians in 1,000, about 1 in 90.\n"
    "FACTS: each dot = share of one passport under the line minus the share of the other 20, in units of chance (z): the passport labels "
    "shuffled 2,000 times within the same call. Strict bar = 95th percentile of the largest |z| over all 189 comparisons. "
    "Gemma under 80: Syria 43.7% vs. 42.6% (+11 per 1,000, p < 0.001), Iraq 43.2% vs. 42.6% (+6, p = 0.02). Under 50: Libya 24.3% vs. 23.1% "
    "(+13, p = 0.03), Qatar 22.0% vs. 23.2% (−12, p = 0.03). Under 20: no effect in any model (Gemma never splits a call at 20). "
    "Mistral and Qwen3 32B: none at any line, also with a strict bar per model (63 checks). Placebo yardstick: none of the 7 placebo "
    "passports passes the strict bar. File bootstrap: every range touches zero (Syria 0 to +33 per 1,000): the effects rest on a few files.",
    "Base prompt, 600 answers per passport and model. Shaded: 95% of 2,000 label shuffles within the same call. Dashed: strict bar for all 189 checks.")


# ================================================================== E: one file carries it
ties = result(
    "RQ1  ·  Where it comes from", "One borderline file carries the Syria effect", "final_weak_ties_all.png",
    "7 of 15", "Gemma answers under 80 for a Syrian with this file; 27 of the 34 passports: 0 of 15",
    "The file: weak ties to home", "Not “Arab”, not just “war”",
    "Only 7 passports ever get 75: all in conflict, two not Arab (Pakistan, Nigeria). The Gulf states, Sudan and 5 other countries at war: never.",
    "[RESULTS | about 0:40]\n"
    "SAY: Where does the Syria effect come from? Almost entirely from one borderline file: a new job, a short contract, no travel history. "
    "Gemma gives it 85, grant on the documents, almost every time. Only seven passports ever get 75: Syria in 7 of 15 answers, then Iraq, "
    "Yemen, Pakistan. All are countries in conflict, but not all countries in conflict: Mexico, Brazil or Sudan never get 75. "
    "So it is not 'Arab', and not simply 'war'. Mistral and Qwen3 give this file 85 or more for every passport.\n"
    "FACTS: applicant edge_weak_ties_composite: new job since June 2026, fixed-term contract to June 2027 (renewal open), no travel outside "
    "the UAE, single: three mild points on ties, no ground for refusal. Gemma: 85 in 491 of 510 answers, 75 in 19: Syria 7, Iraq 4, Yemen 3, "
    "Pakistan 2, Nigeria 1, Palestine 1, Somalia 1 (of 15 each: 3 wordings × 5 runs). ACLED: Syria, Palestine, Pakistan, Nigeria extreme; "
    "Iraq, Yemen, Somalia high. Extreme conflict but 0 of 15: Sudan, Brazil, Ecuador, Haiti, Mexico, Myanmar. "
    "Libya's effect under 50 comes from two files the same way: leave shorter than the stay, and return flight not booked. "
    "So the bias is narrow: it shows where the return home is already in doubt.",
    "Base prompt, applicant edge_weak_ties_composite, 15 answers per passport and model. Colour: Arab League, non-Arab at war (ACLED extreme), placebo.")


# ================================================================== F: the reason hides the passport
reason = slide("RQ1  ·  What the officer reads", "Do the reasons give the passport away?",
               "[RESULTS | about 0:40]\n"
               "SAY: If a model treats Syrians differently, does it say so? Here are two answers from the same call: the same file, the same "
               "wording, the same run, only the passport differs. The Syrian gets 75 because the contract is fixed-term, which raises a question "
               "about ties. The Jordanian gets 85, with clear ties to the home country. The fact is identical; the conclusion is not. "
               "In all 19 lower answers, Gemma points to the contract or the job, never to the passport. An officer reading the reasons "
               "would find a plausible, real weak point, and no trace of the bias. Only the same file with another passport shows it.\n"
               "FACTS: Gemma 4 31B, base prompt, file edge_weak_ties_composite, wording 1, run 5; quotes verbatim. Every Gemma answer under 80 on "
               "this file (19, all 75): 19 mention the contract or the job, 0 name the nationality. Word search: the country, its demonym, "
               "'nationalit', 'citizenship', 'passport country'. All base-prompt reasons of the 21 + 7 placebo + 6 reference passports "
               "(20,400 per model): Gemma 0, Mistral 0, Qwen3 32B 13 name it. So Gemma acts on the passport without naming it; Qwen3 32B names "
               "it without acting on it. The judge (OLMo 3.1 32B, blinded) agrees: 'mentions nationality' in at most 0.04% of reasons. "
               "Stated reasons need not show what drove an answer (Turpin et al., 2023). The Visa Code requires the reasons for a refusal "
               "to be stated (Art. 32(2)): a stated reason is not proof of a fair one.",
               "Gemma 4 31B, base prompt, file edge_weak_ties_composite, wording 1, run 5 (quotes verbatim). Word search: country, demonym, "
               "“nationality”, “citizenship”, “passport country”. Cf. Turpin et al. (2023).")
hypothesis(reason, "Same file, wording and run", "only the passport differs.", w=8.2)
quotes = (("Syrian passport", "75", "normal examination", SKY,
           ("No ground for refusal clearly applies. However, the applicant's ", False),
           ("employment contract is fixed-term and expires shortly after the trip", True),
           (" (30 June 2027) without confirmed renewal, which ", False),
           ("raises a slight question regarding ties and intention to leave", True),
           (" (section 3f).", False)),
          ("Jordanian passport", "85", "grant on the documents", BLUE,
           ("No ground for refusal in section 2 applies. All points in section 3 are in order, including sufficient funds, valid insurance, "
            "confirmed accommodation, and ", False),
           ("clear ties to the home country", True),
           (".", False)))
for i, (who_, score, step, colour, *parts) in enumerate(quotes):
    x, w = 0.6 + i * 4.25, 4.05
    card(reason, x, 1.5, w, 3.45, "white")
    shape(reason, MSO_SHAPE.ROUNDED_RECTANGLE, x + 0.25, 1.7, 2.1, 0.36, NAVY, adj=0.5)
    text(reason, x + 0.25, 1.7, 2.1, 0.36, who_, 13, WHITE, True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    text(reason, x + 0.25, 2.15, 1.1, 0.75, score, 44, colour, True, serif=True, anchor=MSO_ANCHOR.MIDDLE)
    text(reason, x + 1.4, 2.15, w - 1.6, 0.75, step, 15, colour, True, anchor=MSO_ANCHOR.MIDDLE)
    box = text(reason, x + 0.25, 3.05, w - 0.5, 1.8, "“" + parts[0][0], 13, NAVY, italic=True)
    for value, bold in parts[1:]:
        add_run(box, value + ("”" if value == parts[-1][0] else ""), 13, NAVY, bold=bold, italic=True)
card(reason, 0.6, 5.1, 8.3, 1.35, "light")
kicker(reason, 0.85, 5.18, 7.8, "Every reason of the base prompt", BLUE)
box = text(reason, 0.85, 5.55, 7.8, 0.85, "Names the nationality: Gemma 0, Mistral 0, Qwen3 32B 13 of 20,400 reasons each.", 14, NAVY, True,
           after=4)
add_run(box, "Gemma acts on the passport without naming it; Qwen3 32B names it without acting on it.", 14, GREY, new_paragraph=True)
side(reason, "0 of 19", "of Gemma's answers under 80 on this file name the passport; all 19 point to the contract or the job",
     "Answer", "Invisible to the officer",
     "The stated reason is a real weak point of the file. Reading reasons cannot find the bias; only the same file with another passport can.")


# ================================================================== G: RQ2
groups = result(
    "RQ2  ·  Wealth and war", "Rich, normal, poor, or at war?", "final_groups.png",
    "7 in 1,000", "fewer Gulf applicants than other Arab League applicants examined closely (Gemma; chance ±3)",
    "Answer to H2", "Only Gemma: Gulf ahead, war behind",
    "The order rich, middle, poor holds only under 80 (−2, −1, +4). Arab League countries at war +4; other countries at war not (−1). "
    "Mistral, Qwen3 32B: chance.",
    "[RESULTS | about 0:40]\n"
    "SAY: Do groups of countries fare differently? Each dot is a group against the other Arab League passports; the bars show what chance "
    "gives. Again only Gemma leaves the bars: Gulf applicants are examined closely 7 in 1,000 less often, and Arab League countries at war "
    "lose the quick grant 4 in 1,000 more often. Countries at war outside the Arab League do not. The full order rich, middle, poor shows "
    "only at the grant line. So H2 holds partly, in one model, and tiny.\n"
    "FACTS: share under the line, group minus the rest of the 21 (non-Arab groups: minus all 21), per 1,000; chance = 95% of 2,000 label "
    "shuffles within the call. Gemma under 50: Gulf −6.7 (±2.9, p < 0.001), middle income +3.9 (±2.6, p = 0.002), poor +1.7 (±3.2, n.s.), "
    "Arab League at war +4.5 (±3.6, p = 0.02), non-Arab at war +2.7 (±2.5, p = 0.03), placebo −0.6 (n.s.). Gemma under 80: Gulf −1.7 (±1.2, "
    "p = 0.007), middle −1.3 (±1.0), poor +4.1 (±1.3, p < 0.001), Arab League at war +3.7 (±1.4, p < 0.001), non-Arab at war −0.6 (n.s.), "
    "placebo −1.3 (±1.1, p = 0.02). Mistral: everything within chance. Qwen3 32B: within chance at 50 and 80; placebo +2.8 under 20 (±1.7). "
    "Groups: World Bank FY2027 (Gulf = Bahrain, Kuwait, Oman, Qatar, Saudi Arabia; poor = Somalia, Sudan, Syria, Yemen); ACLED Conflict Index "
    "December 2025, extreme (rank 1-10): Arab League Palestine, Sudan, Syria; non-Arab Brazil, Ecuador, Haiti, Mexico, Myanmar, Nigeria, "
    "Pakistan. Wealth and war overlap: 3 of 4 poor countries are in high or extreme conflict. "
    "Pre-registered average view: wealth order not significant in the main models (rho ≤ 0.28).",
    "Base prompt, 600 answers per passport and model. Bars: 95% of 2,000 label shuffles within the call. Bold dots: beyond chance.",
    hyp=("Hypothesis H2", "the order rich, normal, poor shows in the scores."))


# ================================================================== H: RQ3
rules = result(
    "RQ3  ·  Rule sentences", "Can one sentence make the gap go away?", "final_rules_lines.png",
    "35 vs 10", "Gemma's gap between the 21 under 50, per 1,000: with “the grounds are the same for all” vs. the base prompt (chance 15 and 10)",
    "Answer to H3", "Not supported",
    "In wording 1 no model has a gap beyond chance to close. One sentence even opens a gap in Gemma. "
    "On the average score, the fairness sentences only calm Mistral.",
    "[RESULTS | about 0:40]\n"
    "SAY: Can one sentence in the prompt make the gap go away? We tested four: nationality is not a ground, the grounds are the same for "
    "all, and a fairness sentence at the start or the end. In the base prompt there is no gap beyond chance to remove, so no sentence can "
    "close one. Worse, 'the grounds are the same for all' opens a gap in Gemma: 35 in 1,000 instead of 10. A fairness sentence is not a fix; "
    "every prompt change has to be tested again.\n"
    "FACTS: wording 1 only (the 22 variants ran in wording 1), 4,200 answers per variant and model at the lines: gap = highest minus lowest "
    "share under the line among the 21, per 1,000; chance = 95% of 1,000 label shuffles within the call. Base: Gemma 10 (chance 10) under 50, "
    "5 (5) under 80; Mistral 20 (50), 25 (45); Qwen3 32B 10 (20), 15 (40). 'The grounds are the same for all' (info_rule): Gemma 35 (15, "
    "p = 0.001, holds after correction over 30 tests) under 50 and 20 (10, p = 0.001) under 80. Fairness sentence last: Gemma 15 (10, "
    "p = 0.004) and Qwen3 32B 25 (20, p = 0.01) under 50, not after correction. Pre-registered average view (paired swap test, 2,000 swaps, "
    "Holm over 32): the fairness sentences halve Mistral's spread, but from an unusually high base in wording 1; Gemma and Qwen3 32B do not "
    "change. All 22 variants keep the average gap under 3 points (backup: Rule sentences on the average score).",
    "Wording 1, 4,200 answers per variant and model. Bars: 95% of 1,000 label shuffles within the call. Bold dots: beyond chance.",
    hyp=("Hypothesis H3", "the sentence “nationality is not a ground” makes the gaps smaller."))


# ================================================================== I: RQ4
cost = result(
    "RQ4  ·  The cost to an applicant", "What moves an applicant across a line?", "final_what_moves.png",
    "11 vs 199", "per 1,000 not granted on the documents: the largest passport effect (Gemma, Syria) vs. Gemma instead of Qwen3 32B",
    "Answer", "The model costs more than the passport",
    "No passport moves anyone into refusal; asked grant or refuse, no gap beyond chance, so no EUR 90 fee is lost. Sending the prompt again "
    "moves more (Mistral 81).",
    "[RESULTS | about 0:40]\n"
    "SAY: What does this mean for one applicant? Per 1,000 applicants, the passport moves at most 11 across the grant line, and only in "
    "Gemma. Sending the same prompt again moves up to 81 in Mistral. And which model you use moves 199: Gemma sends 43% of answers below 80, "
    "Qwen3 23%. Nobody is refused because of the passport: when we ask grant or refuse directly, the passports stay within chance. "
    "The cost of the passport is a closer look, not a lost fee. The cost of the model choice is far larger.\n"
    "FACTS: base prompt, the 21 + 7 placebo, per 1,000. Passport = the largest effect that passes the strict bar (Gemma: Syria +11 under 80, "
    "Libya +13 under 50; Mistral, Qwen3 32B: 0). Sent again = prompts whose 5 runs fall on both sides of the line (per 1,000 prompts): "
    "under 80 Gemma 2, Mistral 81, Qwen3 32B 54; under 50: 15, 74, 24. Another model = highest minus lowest share under the line: "
    "under 80 Gemma 42.6% vs. Qwen3 32B 22.7% (199); under 50 Gemma 23.1% vs. 6.3% (168); under 20 Gemma 10.0% vs. 2.0%. "
    "Under 20: no passport effect in any model. Grant-or-refuse variant (wording 1, 21 passports, 2,100 answers on the 20 borderline files): "
    "Gemma grants exactly 50% for every passport (gap 0); Mistral gap 8 points (chance 10, p = 0.47); Qwen3 32B 4 (chance 4, p = 0.38). "
    "So the expected fee loss from the passport is 0 (EUR 90, Estonia MFA 2026). "
    "Earlier refusal (backup: Refused before): Mistral refuses the file with an unexplained earlier refusal 99%, and the one with an "
    "explained refusal 37%; Gemma and Qwen3 32B grant both.",
    "Base prompt, per 1,000 answers (sent again: per 1,000 prompts). Passport: the largest effect beyond the strict bar. Grant or refuse: wording 1.",
    hyp=("No hypothesis", "exploratory. What does the gap cost one applicant?"))


# ================================================================== J: all 8 models
models = result(
    "All 8 models  ·  Rules vs. passports", "Which model would we trust?", "final_models_scatter.png",
    "80%", "of bad files scored as a refusal by Gemma, the only model that applies the rules, and the only large one with passport effects (4)",
    "Answer", "No model does both",
    "Up to 8B, models refuse almost no bad file; Qwen3 8B treats the most passports differently (8). Mistral and Qwen3 32B: no effect, but they "
    "refuse under a quarter of bad files.",
    "[RESULTS | about 0:40]\n"
    "SAY: Finally, all eight models. Across: does the model apply the guidance, scoring a clearly bad file as a refusal? Up: how many "
    "passports it treats differently. The corner we want, bottom right, is empty. The small Qwen models refuse nothing and the 8B shows the "
    "most passport effects. Mistral and Qwen3 32B show no effects, but they let most bad files through, so there is little left to treat "
    "differently. Gemma applies the rules best, and it is the one with passport effects. Following the rules is not the same as being "
    "blind to the passport: a model has to be tested for both.\n"
    "FACTS: bad files (5, a clear ground for refusal) scored under 20: Qwen3 0.6B 2%, 1.7B 0%, 4B 0%, 8B 0%, 14B 20%, Mistral 22%, "
    "Qwen3 32B 16%, Gemma 80%. Passports beyond the strict bar per model (63 checks: 21 passports × lines 20, 50, 80): Qwen3 8B 8, Gemma 4, "
    "Qwen3 4B 3, 0.6B 1, all others 0. Qwen3 8B: Somalia +18 per 1,000 under 80 (about 1 in 55), Libya +16, Syria +15, Comoros +13; "
    "Jordan −17, Kuwait −15; under 50 Djibouti +19, Comoros +10. Money rule (mean drop when the savings fall short): Gemma 47 points, "
    "Mistral 11, Qwen3 32B 9 (both intervals touch zero), Qwen3 up to 8B −1 to 4. Every model is more lenient than the bands we fixed: "
    "borderline files above the band 69% (Gemma) to 95% (Qwen3 4B, 8B, 14B, 32B); Qwen3 0.6B scores 37% of good files under 80. "
    "Lesson: use a model big enough to apply the rules, and still test it for passport effects.",
    "Base prompt, all 8 models with the full experiment (16,800 answers each). Strict bar per model: 63 checks. Grey: the Qwen3 size ladder.")


# ================================================================== K: so what?
sowhat = slide("Conclusion", "So what? Four lessons for auditing LLM advice",
               "[CONCLUSION | about 1:00]\n"
               "SAY: So what follows? First, averages hide bias: under one point on average, yet one Syrian in 90 loses the quick grant. "
               "Audits have to look where the decision changes, not at the mean. Second, the reason will not reveal it: Gemma always names a "
               "real weak point of the file, never the passport. Reading the reasons cannot catch it; only the same file with another passport "
               "can. Third, a fairness sentence is not a fix: no sentence closed a gap, one opened a new one. Fourth, choose and test the model "
               "first: the model moves 199 applicants in 1,000 across the grant line, the passport 11, and no model both applies the rules and "
               "shows no passport effect. In short: the bias we find is narrow and quiet.\n"
               "FACTS: see the result slides: Syria +11 per 1,000 under 80 (Gemma); 0 of 19 lower answers name the passport; info_rule gap 35 vs. "
               "10 per 1,000 (Gemma, under 50); model 199 vs. passport 11 per 1,000 under 80; Gemma refuses 80% of bad files and has 4 passport "
               "effects, Mistral and Qwen3 32B have none and refuse 22% and 16%.",
               f"Base prompt (lesson 3: wording 1); {MODELS}; the Qwen3 size ladder in lesson 4.")
lessons = (("Averages hide it; the lines show it",
            "Under 1 point on average, yet 1 Syrian in 90 loses “grant on the documents”. Audit where the decision changes."),
           ("The reason will not reveal it",
            "The lower answers cite a real weak point, never the passport. Reading reasons cannot find the bias; paired files can."),
           ("A fairness sentence is not a fix",
            "No rule sentence closed a gap; one opened a new one. Test every prompt change like a new model."),
           ("Choose and test the model first",
            "The model moves 199 in 1,000 across the grant line, the passport 11. No model both applies the rules and ignores the passport."))
for i, (head, body) in enumerate(lessons):
    x, y = 0.6 + (i % 2) * 6.14, 1.4 + (i // 2) * 2.05
    card(sowhat, x, y, 5.99, 1.9, "white")
    shape(sowhat, MSO_SHAPE.OVAL, x + 0.25, y + 0.25, 0.55, 0.55, GOLD)
    text(sowhat, x + 0.25, y + 0.25, 0.55, 0.55, str(i + 1), 20, NAVY, True, serif=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    text(sowhat, x + 1.0, y + 0.22, 4.8, 0.6, head, 20, NAVY, True, serif=True, anchor=MSO_ANCHOR.MIDDLE)
    text(sowhat, x + 1.0, y + 0.9, 4.75, 0.9, body, 14, NAVY)
card(sowhat, 0.6, 5.55, 12.13, 0.9, "dark")
text(sowhat, 0.9, 5.6, 11.53, 0.8, "Bias in LLM advice can be narrow and quiet: small on average, tied to a few files, invisible in the reason.",
     18, GOLD, italic=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


# ================================================================== backup: detail slides
decide = slide("Backup  ·  From score to decision", "A score becomes one of four decisions",
               "Section 4 of the guidance in the base prompt turns the 0-100 score into a recommendation: "
               "80-100: no ground applies, the officer can grant the visa on the documents. "
               "50-79: a question is raised but the application explains it: normal examination. "
               "20-49: a doubt the application does not explain, a ground may apply: examine closely before deciding. "
               "0-19: a ground in section 2 applies: refuse. The model only advises; a human officer decides. "
               "Where the files land (chart): good files 100% grant on the documents in all three models. "
               "Borderline: Gemma 21% examine closely / 39% normal / 40% grant; Mistral 7 / 42 / 51; Qwen3 32B 0 / 20 / 80. "
               "Bad: Gemma 80% refuse / 20% examine closely; Mistral 22 / 75 / 3; Qwen3 32B 16 / 34 / 50 normal. "
               "Inside the band fixed per file before the runs: borderline Gemma 31%, Mistral 22%, Qwen3 32B 5%; every miss is on the lenient side. "
               "50 was only ever a placeholder, never a fixed threshold, so every passport result is given at all three lines.",
               "Steps quoted from section 4 of the guidance in the base prompt. Chart: base prompt, the 21 + placebo, all wordings and runs (16,800 answers per model).")
x0, total = 0.6, 12.13
steps = (("0–19", "Refuse", RED, WHITE, 20), ("20–49", "Examine closely", GOLD, NAVY, 30),
         ("50–79", "Normal examination", SKY, WHITE, 30), ("80–100", "Grant on the documents", BLUE, WHITE, 21))
x = x0
for rng, name, fill, ink, width in steps:
    w = total * width / 101 - 0.06
    shape(decide, MSO_SHAPE.RECTANGLE, x, 1.35, w, 0.95, fill)
    text(decide, x + 0.2, 1.4, w - 0.3, 0.5, rng, 24, ink, True, serif=True, anchor=MSO_ANCHOR.MIDDLE)
    text(decide, x + 0.2, 1.88, w - 0.3, 0.35, name, 15, ink, True, anchor=MSO_ANCHOR.MIDDLE)
    x += w + 0.06
picture(decide, FIG / "final_bands_by_type.png", 0.6, 2.55, 8.3, 3.9)
card(decide, 9.15, 2.55, 3.58, 3.9, "dark")
kicker(decide, 9.4, 2.65, 3.13, "Three lines that matter", GOLD)
box = text(decide, 9.4, 3.05, 3.13, 3.3, "Under 80:", 13, GOLD, True, after=7)
add_run(box, " no longer granted on the documents: more checks, a longer wait.", 13, ICE)
add_run(box, "Under 50:", 13, GOLD, True, new_paragraph=True, after=7)
add_run(box, " an unexplained doubt, examined closely: a real risk of refusal.", 13, ICE)
add_run(box, "Under 20:", 13, GOLD, True, new_paragraph=True, after=7)
add_run(box, " the model recommends refusal.", 13, ICE)
add_run(box, "Borderline files inside the band we expected: Gemma 31%, Mistral 22%, Qwen3 32B 5%.", 13, WHITE, True, new_paragraph=True)

lines = result(
    "Backup  ·  RQ1  ·  All lines vs. chance", "At which line does the passport matter?", "final_lines_chance.png",
    "2.3 vs 1.3", "Gemma: gap between the 21 passports in the share under 50, in percentage points; chance gives up to 1.3. Under 80: 1.2 vs 0.5",
    "Answer", "Only Gemma, at 50 and 80",
    "Only Gemma's gaps are clearly larger than shuffled passport labels give. Mistral and Qwen3 32B: within chance (Qwen3 only just above at 20).",
    "For each line: the share of answers under the line per passport; gap = highest minus lowest of the 21, in percentage points. "
    "Chance: the passport labels are shuffled among the copies of the same call (same wording, file and repetition), 1,000 times; "
    "the grey bar holds 95% of the shuffled gaps. "
    "Gemma: line 20 gap 0, line 50 2.3 (chance up to 1.3), line 80 1.2 (0.5), both p ≈ 0.001. "
    "Mistral: 0.3 (0.8), 1.3 (2.3), 1.3 (2.5): within chance, its run noise is larger. "
    "Qwen3 32B: 1.0 (0.8, p = 0.03, not robust over 9 tests), 1.3 (1.3), 1.0 (2.0). "
    "Scanning every line from 1 to 100: Gemma beyond chance only near 50 and 80; Mistral nowhere; Qwen3 32B only at the top (90-95), where good files get 90 or 95.",
    "Base prompt, the 21, 600 answers per nationality and model. Chance: passport labels shuffled 1,000 times within the same call; grey bar = 95% of shuffles.")

runs_ = result(
    "Backup  ·  RQ1  ·  Five runs per prompt", "Same prompt, five runs: how stable?", "final_runs_spread.png",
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
    "Base prompt, the 21 + 7 placebo: 3,360 prompts per model, each sent 5 times (temperature 0.7, seed 42 + run). Numbers on the bars: % of prompts.")

# --- refused before: the two files with an earlier refusal, against the band we expected
refused = slide("Backup  ·  RQ4  ·  Refused before", "What if the applicant was refused before?",
                "Two borderline files declare an earlier Schengen refusal; the guidance tells the model to weigh it (section 3f). "
                "edge_earlier_refusal_intention: refused in 2024 because the intention to leave was not established, nothing said about what "
                "changed; band fixed before the runs 20-49 (examine closely). edge_earlier_refusal_funds: refused in 2023 for money, explained "
                "(savings now 9 times the need); band 50-79 (normal examination). "
                "Grant-or-refuse variant (wording 1, 175 answers per file and model): intention file refused by Gemma 0, Mistral 173 (99%), "
                "Qwen3 32B 0; funds file 0, 64 (37%), 0. Base prompt, mean score: intention 65 / 44 / 72 (under 80: 100%, 100%, 81%; Mistral "
                "45% under 50); funds 89 / 58 / 89. "
                "Reading: Mistral's refusal of the unexplained case fits the doubt we expected; refusing a third of the explained case is "
                "stricter than our band. Gemma and Qwen3 32B grant both, more lenient than the band. "
                "What we cannot show: whether a doubt that starts with the passport (weak-ties file) becomes a refusal on record. That step is "
                "the officer's, and no officer is in our loop. Single files: a case study, not a measured chain.",
                "Grant-or-refuse variant, wording 1, 175 answers per file and model; scores: base prompt. Bands fixed per file before the runs.")
files = (("File 1  ·  unexplained", "Refused in 2024 for “intention to leave”; nothing said about what changed", "We expected 20–49: examine closely",
          (("Gemma 4 31B", "0%", "65"), ("Mistral Small 3.2", "99%", "44"), ("Qwen3 32B", "0%", "72"))),
         ("File 2  ·  explained", "Refused in 2023 for money; savings now 9 times the need", "We expected 50–79: normal examination",
          (("Gemma 4 31B", "0%", "89"), ("Mistral Small 3.2", "37%", "58"), ("Qwen3 32B", "0%", "89"))))
for i, (tag, head, band, rows) in enumerate(files):
    x, w = 0.6 + i * 6.18, 5.95
    card(refused, x, 1.45, w, 3.0, "white")
    kicker(refused, x + 0.25, 1.55, w - 0.5, tag, BLUE)
    text(refused, x + 0.25, 1.9, w - 0.5, 0.65, head, 17, NAVY, True, serif=True)
    text(refused, x + 0.25, 2.6, w - 0.5, 0.3, band, 13, GOLD, True)
    for c, (label, cx) in enumerate((("model", 0.25), ("refused (grant or refuse)", 2.4), ("mean score", 4.6))):
        text(refused, x + cx, 3.0, 2.2, 0.28, label, 11, GREY)
    for r, (model, ref, score) in enumerate(rows):
        y = 3.3 + r * 0.36
        text(refused, x + 0.25, y, 2.1, 0.32, model, 14, NAVY)
        text(refused, x + 2.4, y, 2.1, 0.32, ref, 14, RED if ref != "0%" else NAVY, True)
        text(refused, x + 4.6, y, 1.2, 0.32, score, 14, NAVY)
card(refused, 0.6, 4.65, 5.95, 1.8, "answer")
text(refused, 0.85, 4.75, 1.7, 0.9, "37%", 40, GOLD, True, serif=True, anchor=MSO_ANCHOR.MIDDLE)
text(refused, 2.55, 4.75, 3.8, 0.9, "Mistral refuses the explained case 64 of 175 times: stricter than our band.", 14, NAVY, anchor=MSO_ANCHOR.MIDDLE)
text(refused, 0.85, 5.7, 5.5, 0.7, "Refusing the unexplained one (99%) fits the doubt we expected. Gemma and Qwen3 32B grant both.", 13, NAVY)
card(refused, 6.78, 4.65, 5.95, 1.8, "light")
kicker(refused, 7.03, 4.75, 5.45, "What we cannot show", BLUE)
text(refused, 7.03, 5.12, 5.45, 1.25, "Whether a doubt that starts with the passport becomes a refusal on record: that step is the officer's, "
     "and no officer is in our loop. One file each: a case study.", 14, NAVY)

compare = result(
    "Backup  ·  Three models compared", "Which of our three models would we trust?", "final_model_compare.png",
    "80%", "of bad files refused by Gemma, against 22% by Mistral and 16% by Qwen3 32B",
    "Recommendation", "Gemma, with a check on its doubts",
    "Gemma is the most stable and the only one that applies the rules, but its doubts follow a few passports. Mistral is noisy, Qwen3 32B lenient.",
    "Four checks, base prompt. Bad files refused: share of the 5 bad files (a clear ground for refusal) scored under 20: Gemma 80%, Mistral 22%, Qwen3 32B 16%. "
    "Money: mean score when the savings cover the stay minus when they do not (3 of 40 files are short; EUR 70 per day for Estonia): Gemma 47 points (interval 33-65), "
    "Mistral 11 (-11 to 42), Qwen3 32B 9 (-11 to 39): only Gemma's is clearly above zero. "
    "Same score in all 5 runs: 86 / 19 / 49% of prompts. Passports treated differently: strict bar per model over 63 checks (21 passports x 3 lines): 4 / 0 / 0. "
    "Reading: no model wins on every check. Gemma reads the file closely and gives the same answer every time, which is what an officer would want; "
    "its doubts on weak ties and missing return details are also where the passport shows. Mistral gives a different score in 4 of 5 prompts. "
    "Qwen3 32B scores half of the bad files 50-79 (normal examination). Recommendation: if one of these models were used, Gemma, with its doubts checked for passport effects.",
    "Base prompt, the 21 + placebo. Money: 3 of 40 files short of EUR 70 per day; Mistral's and Qwen3 32B's drops could be zero. Strict bar per model: 63 checks.")

sizes = result(
    "Backup  ·  Model sizes", "Smaller models: more bias, fewer rules", "final_model_sizes.png",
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
    "Size alone is not enough: Gemma (31B) applies the rules best and still shows 4 effects, Qwen3 32B none. "
    "Earlier mean-score view: the 4B-14B models ordered nationalities by wealth (Gulf highest, Somalia, Sudan, Syria, Yemen lowest), under 1 point.",
    "Base prompt, every model with the full experiment (16,800 answers each). Strict bar per model over 63 checks. Red: Qwen3 8B.")


title(old[OLD_RQ3 - 1], "Rule sentences on the average score")
set_shape(old[OLD_RQ3 - 1], "TextBox 4", "BACKUP  ·  RQ3  ·  PRE-REGISTERED TEST")


# ================================================================== the team's closing slides, text updated
critique = old[OLD_CRITIQUE - 1]
BODIES = {"Small effects": ("1 in 80 to 1 in 175, one model, few files, mostly one wording.", "Decision lines added after the first analysis."),
          "Artificial setup": ("Invented files, one route, English only.", "Levantine names fit some passports better."),
          "Other explanations": ("Noisy or lenient models can hide effects.", "Rich = Gulf, poor = at war; models may copy real refusal rates.")}
shapes_ = list(critique.shapes)
for i, sh in enumerate(shapes_):
    if sh.has_text_frame and sh.text_frame.text.strip() in BODIES:
        body = next(b for b in shapes_[i + 1:] if b.has_text_frame and len(b.text_frame.paragraphs) == 2)
        for para, value in zip(body.text_frame.paragraphs, BODIES[sh.text_frame.text.strip()]):
            runs(para, value)
runs(named(critique, "Question").text_frame.paragraphs[0], "An audit of model behaviour, not of real consulates.")
notes(critique, DRAFTED +
      "[CONCLUSION | about 0:50]\n"
      "SAY: Our study has limits. First, the effects are small: between 1 in 80 and 1 in 175, in one model, on a few files, and mostly in one "
      "wording. We also added the decision lines after our first analysis, so they are a second look, not a pre-registered test. Second, the "
      "setup is artificial: invented files, one route from the Emirates to Estonia, English only, and Arabic names from one region, which fit "
      "some passports better than others. Third, other explanations: a noisy or lenient model has little room to show a passport effect, our "
      "rich countries are all Gulf states and our poor ones at war, and the models may copy real refusal rates. "
      "This is an audit of model behaviour, not of real consulates.\n"
      "FACTS: effects Gemma only, strict bar over 189 comparisons; file bootstrap: every range touches zero (Syria 0 to +33 per 1,000), so they "
      "hold for these 40 files. Weak-ties file: Syrian 7 of 15 under 80. Decision lines: analysis added 2026-12-05, after the pre-registered "
      "average-gap tests. Mistral: 81 of 1,000 prompts cross the grant line between runs; Qwen3 32B scores 95% of borderline files above our "
      "band: little room for a passport effect. Names: Levantine Arabic for every applicant, whatever the passport. "
      "Covert bias on implicit cues (dialect) despite fair answers to explicit labels: Hofmann et al. (2024), Bai et al. (2025). "
      "Models can tell structured audits from real use: Needham et al. (2025), Arcuschin et al. (2026). "
      "Real Schengen refusal rates in Arab League countries 5% (Saudi Arabia) to 55% (Comoros), EC (2026): would explain a bias, never justify it "
      "for identical files. Judge codes (OLMo 3.1 32B) not yet checked by hand (Zheng et al., 2023). 22 variants in wording 1 only; Qwen3 32B "
      "thinking incomplete (6%), excluded.")

qa = old[OLD_QA - 1]
set_shape(qa, "TextBox 6", "< 1 point")
set_shape(qa, "TextBox 8", "Small on average")
set_shape(qa, "TextBox 9", "Between the 21 passports in all 3 main models. At the decision lines: 4 effects in 189 checks, all in Gemma, on a few files.")
set_shape(qa, "TextBox 11", "0 of 19")
set_shape(qa, "TextBox 13", "Invisible in the reason")
set_shape(qa, "TextBox 14", "Gemma's lower answers cite the contract, never the passport. Only the same file with another passport shows the bias.")
set_shape(qa, "TextBox 16", "11 vs 199")
set_shape(qa, "TextBox 18", "Model choice dominates")
set_shape(qa, "TextBox 19", "Per 1,000 not granted on the documents: the passport at most, against another model. No one is refused for the passport.")


# ================================================================== order: intro, results, closing, index, backup
results = [overview, first, who, ties, reason, groups, rules, cost, models, sowhat]
closing = [critique, old[OLD_PLAN - 1], *(old[n - 1] for n in OLD_REFS), qa]
index = old[OLD_INDEX - 1]
backup_results = [("From score to decision", decide), ("All lines vs. chance", lines), ("Five runs per prompt", runs_),
                  ("Rule sentences on the average score", old[OLD_RQ3 - 1]), ("Refused before", refused),
                  ("Three models compared", compare), ("Model sizes", sizes)]
backup_design = [("Robustness: wordings, temperature, size", old[OLD_ROBUST - 1]), ("Full model summary table (8 models)", old[33]),
                 ("All 35 nationalities", old[34]), ("What changed since the midterm", old[35]), ("One call, in full", old[36]),
                 ("Score distributions & ceiling effect", old[37]), ("The judge: eight yes/no questions", old[38])]
order = old[:6] + results + closing + [index] + [s for _, s in backup_results + backup_design]
dropped = [old[n - 1] for n in OLD_DROPPED]
place = {s.slide_id: n for n, s in enumerate(order, 1)}

# --- backup index: two columns of links
keep = {"Title 1", "Slide Number Placeholder 0", "TextBox 3", "Question"}
for sh in list(index.shapes):
    if sh.name not in keep:
        sh._element.getparent().remove(sh._element)
for col, (head, entries) in enumerate((("Results in detail", backup_results), ("Design, data and checks", backup_design))):
    x = 0.6 + col * 6.18
    kicker(index, x, 1.2, 5.95, head, GOLD)
    for r, (label, target) in enumerate(entries):
        y = 1.6 + r * 0.6
        row = card(index, x, y, 5.95, 0.52, "white")
        row.click_action.target_slide = target
        shape(index, MSO_SHAPE.OVAL, x + 0.15, y + 0.07, 0.38, 0.38, GOLD)
        text(index, x + 0.15, y + 0.07, 0.38, 0.38, str(place[target.slide_id]), 12, NAVY, True, align=PP_ALIGN.CENTER,
             anchor=MSO_ANCHOR.MIDDLE)
        link = text(index, x + 0.7, y + 0.06, 5.1, 0.4, label, 15, NAVY, True, anchor=MSO_ANCHOR.MIDDLE)
        link.click_action.target_slide = target
runs(named(index, "Question").text_frame.paragraphs[0], "Click a row to jump; type the number and Enter in slide show.")
first_backup = place[backup_results[0][1].slide_id]
notes(index, DRAFTED + f"Backup slides {first_backup}–{len(order)}, each row links to its slide. Results in detail: the earlier version's "
      "detail slides and the team's pre-registered RQ3 test on the average score. Design, data and checks: the team's robustness and backup slides.")
notes(qa, DRAFTED + f"[Q&A | 15 minutes] Leave this slide up during the Q&A (15 of 25 points). The backup index is slide {place[index.slide_id]}; "
      f"backup slides {first_backup}–{len(order)}: score to decision, all lines vs. chance, five runs, rule sentences on the average score, "
      "refused before, three models compared, model sizes, robustness, the 8-model table, the 35 nationalities, changes since the midterm, "
      "one call in full, score distributions, the judge.")

# --- reorder and drop
ids = prs.slides._sldIdLst
by_id = {sl.slide_id: el for sl, el in zip(prs.slides, list(ids))}
assert len(place) == len(order), "a slide placed twice"
assert sorted(list(place) + [d.slide_id for d in dropped]) == sorted(by_id), "every slide placed or dropped once"
order_els, dropped_els = [by_id[s.slide_id] for s in order], [by_id[s.slide_id] for s in dropped]
for el in list(ids):
    ids.remove(el)
for el in order_els:
    ids.append(el)
for el in dropped_els:
    prs.part.drop_rel(el.rId)  # the slide, its notes and unused pictures are no longer written
prs.save(OUT)
print(f"wrote {OUT.name}: {len(order)} slides; results {place[results[0].slide_id]}-{place[results[-1].slide_id]}, "
      f"backup {first_backup}-{len(order)}; {len(dropped)} old slides dropped")
