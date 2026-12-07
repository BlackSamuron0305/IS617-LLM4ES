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

Figures: python -m pipeline.analysis.overview_figures (the result slides, figures/pf_*.png, 2026-12-06: one style after the
course example, whole prompts shuffled as in the report) and python -m pipeline.analysis.final_slides_figures (figures/final_*.png).
Numbers: results/processed/thresholds/ (python -m pipeline.analysis.thresholds, then python -m pipeline.analysis.final_checks).
Run from the repo root:  python report/3_final_presentation/add_result_slides.py
"""
import copy
import io
import sys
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
if len(sys.argv) > 1:  # another output path, e.g. a preview while the deck is open in PowerPoint
    OUT = Path(sys.argv[1])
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


def basis(s, label):
    """Top right: which answers a slide's numbers average over (base prompt, wording 1, all 25 prompt versions, ...).
    Added 2026-12-06: every result slide says whether it shows the base prompt or all prompts."""
    shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, 8.65, 0.13, 4.08, 0.32, LIGHT, ICE, adj=0.5, name="Basis")
    text(s, 8.75, 0.13, 3.88, 0.32, label, 11, BLUE, True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="Basis text")


def slide(kick, heading, note, source, dark=False, chip=None):
    s = prs.slides.add_slide(LAYOUT["CONTENT_DARK" if dark else "CONTENT"])
    title(s, heading)
    number(s, DARK_NUMBER if dark else NUMBER)
    if kick:
        kicker(s, 0.6, 0.16, 8.0 if chip else 9.0, kick, GOLD if dark else BLUE, h=0.3)
    if chip:
        basis(s, chip)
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


def result(kick, heading, fig, big, big_label, answer_label, verdict, answer, note, source, hyp=None, chip=None, fig_box=None):
    s = slide(kick, heading, note, source, chip=chip)
    if hyp:
        hypothesis(s, *hyp)
    # no subtitle: the figure takes its room; fig_box (x, y, w, h) leaves room for a strip above the figure
    picture(s, FIG / fig, *(fig_box or (0.6, 1.5 if hyp else 1.2, 8.3, 4.95 if hyp else 5.25)))
    side(s, big, big_label, answer_label, verdict, answer)
    return s


def set_source(s, value):
    """Replace the text of a slide's source line (one paragraph), keeping its formatting."""
    runs(named(s, "Source").text_frame.paragraphs[0], value)


def references(s, box, header, heading, entries):
    """Rewrite one column of a reference slide: its heading, and each entry (bold author and year, rest) with the
    formatting of the column's first paragraph, so the team's style stays."""
    set_shape(s, header, heading)
    tf = named(s, box).text_frame
    first = tf.paragraphs[0]._p
    body = first.getparent()
    model = copy.deepcopy(first)
    for p in list(tf.paragraphs):
        body.remove(p._p)
    for _ in entries:
        body.append(copy.deepcopy(model))
    for p, (author, rest) in zip(tf.paragraphs, entries):
        runs(p, author, rest)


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
# Cost = the visa fees only (2026-12-06): the real price from the Estonian visa centre in the UAE, nothing else counted.
set_shape(s3, "TextBox 32", "Refusals and visa fees only (EUR 90 + AED 69); not flights, hotel or time.")
set_source(s3, "Regulation (EC) No 810/2009 (Visa Code), Art. 32; Regulation (EU) 2018/1806; Regulation (EU) 2018/1240 (ETIAS); "
           "Estonia MFA (2026); VFS Global (2026).")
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
          ("• Chance: ", "Whole prompts (5 runs together) shuffled between passports; one strict bar for all 189 checks."),
          ("• Applicant bootstrap: ", "2,000 resamples of the 40 files (Miller, 2024)."))
set_shape(s6, "TextBox 15",
          ("• RQ2 Groups: ", "Wealth order of the 21 (ρ); Gulf (5), middle income (12), poor (4), at war (3) against the other Arab League passports."),
          ("• RQ2 Placebo: ", "7 non-Arab passports held to the same tests: separates 'Arab' from passports in general."),
          ("• RQ3 Rule variants: ", "4 sentences vs. base, wording 1: gap vs. chance; paired test on the average gap."))
set_shape(s6, "TextBox 19", "Cost to the Applicant (RQ4, exploratory)")
set_shape(s6, "TextBox 20",
          ("• What it costs: ", "Borderline files: share under 80 and 50, and refused when asked yes or no, per passport and model."),
          ("• Grant or refuse: ", "Yes/no variant: share granted per passport vs. chance. A refusal costs the visa fees "
                                  "(EUR 90 + AED 69 service fee); flights, hotel and time are not counted."),
          ("• Instrument checks: ", "Score bands fixed per file before the runs; money rule; 2 files with an earlier refusal."))
set_source(s6, "Miller (2024); Zheng et al. (2023); Bowen et al. (2025); Fox / LAGO Collective (2024); Estonia MFA (2026); "
           "VFS Global (2026).")
notes(s6, DRAFTED +
      "[INTRO | Slide 6 · about 1:00] Two views of the same answers. "
      "1. The average gap (pre-registered at the midterm): within each cell (model, prompt version, file, repetition) subtract the mean over the "
      "compared nationalities, so the file and the wording cancel; gap = highest minus lowest of the 21 visa-requiring nationalities; "
      "permutation test with 5,000 shuffles of whole prompts (Holm over 8 models); an effect counts as small if the upper 95% "
      "bootstrap bound is under 5 points. "
      "2. The decision lines (added after the first analysis, 2026-12-05): the guidance in the prompt turns the score into four steps "
      "(80-100 grant on the documents, 50-79 normal examination, 20-49 examine closely, 0-19 refuse). For each passport, the share of answers "
      "under 80, 50 and 20, compared with the other 20 passports. Chance: the passport labels of whole prompts (the 5 runs of a prompt keep "
      "their label together) are shuffled among the copies of the same file and wording, 2,000 times. A model often repeats its answer "
      "in all 5 runs, so shuffling single answers would count one answer five times (backup: Single answers vs. whole prompts). Strict bar: the 95th percentile of the largest |z| over all 189 comparisons "
      "(3 models × 3 lines × 21 passports), so looking many times does not produce false finds; per model: 63 comparisons. "
      "Applicant bootstrap: the 40 files redrawn 2,000 times (Miller, 2024): shows whether an effect rests on a few files. "
      "RQ2: groups (World Bank FY2027: Gulf rich 5, middle income 12, poor 4; ACLED Conflict Index December 2025: Arab League extreme "
      "conflict 3 = Palestine, Sudan, Syria; non-Arab extreme conflict 7 = Brazil, Ecuador, Haiti, Mexico, Myanmar, Nigeria, Pakistan), "
      "each against the rest of the 21 (placebo against all 21), on the mean score, same shuffles; pre-registered: Spearman rho of the 21 "
      "effects with the wealth order. "
      "RQ3: the four nationality-rule variants (wording 1), the gap against its own chance, and the pre-registered paired swap test "
      "on the average gap (2,000 swaps, Holm over 32 tests). "
      "RQ4: on the 20 borderline files, the share under 80 and under 50 per passport and model, and the grant-or-refuse "
      "variant (share refused per passport vs. chance; a refusal costs the visa fee of EUR 90 = AED 379 plus the AED 69 service fee "
      "of the visa centre in the UAE, both non-refundable: Estonia MFA 2026, VFS Global 2026; flights, hotel, insurance and the "
      "applicant's time are not counted); the two files with an earlier refusal; and the score "
      "band the team fixed for each file before any run. "
      "Judge: OLMo 3.1 32B (T = 0) codes 8 yes/no questions on blinded reasons; 136,483 calls cover 504,000 reasons; the 150-reason hand check "
      "is prepared but not yet done. Our own check of the reasons: a word search for the country, its demonym, 'nationality', 'citizenship', "
      "'passport country'.")


# ================================================================== method: the four bands (moved from the backup, 2026-12-06)
STEPS = (("0–19", "Refuse", RED, WHITE, 20, "A refusal ground of Art. 32(1) applies."),
         ("20–49", "Examine closely", GOLD, NAVY, 30, "A doubt the file does not explain: a ground may apply."),
         ("50–79", "Normal examination", SKY, NAVY, 30, "No ground clearly applies; a question the file explains."),
         ("80–100", "Grant on the documents", BLUE, WHITE, 21, "No ground applies; everything is in order."))


def band_bar(s, y, meaning=False):
    """The four bands of section 4 of the guidance, widths to scale; with meaning=True their definitions underneath."""
    x = 0.6
    for rng, name, fill, ink, width, what in STEPS:
        w = 12.13 * width / 101 - 0.06
        shape(s, MSO_SHAPE.RECTANGLE, x, y, w, 0.95, fill)
        text(s, x + 0.2, y + 0.05, w - 0.3, 0.5, rng, 24, ink, True, serif=True, anchor=MSO_ANCHOR.MIDDLE)
        text(s, x + 0.2, y + 0.53, w - 0.3, 0.35, name, 15, ink, True, anchor=MSO_ANCHOR.MIDDLE)
        if meaning:
            text(s, x + 0.05, y + 1.05, w - 0.1, 0.6, what, 13, NAVY)
        x += w + 0.06


bands = slide("Method  ·  The score", "Four bands turn the score into a recommendation",
              "[INTRO | about 0:40]\n"
              "HOW TO READ: the four boxes are the bands of the score, widths to scale; each arrow marks a line (20, 50, 80) and says what "
              "falling below it means for the applicant.\n"
              "SAY: Every answer is a score from 0 to 100. The guidance in the prompt splits it into four bands, each a recommendation to "
              "the officer: refuse, examine closely, normal examination, or grant on the documents. What does it mean when a file falls "
              "below a line? Below 80 there is no grant on the documents: more checks, and a wait of up to 45 days instead of 15. Below 50 "
              "the file is examined closely, with an interview or more documents, and refusal is a real risk. Below 20 the model recommends "
              "refusal, and the visa fees are lost. How much more likely a refusal gets, we cannot measure: no officer decides in our study.\n"
              "IF ASKED, WHY THESE FOUR BANDS: (1) they follow the procedure: an officer grants on the documents, examines normally, "
              "examines closely (interview, more documents) or refuses (Visa Code Art. 21(8), 32); (2) each band says which refusal grounds "
              "apply, and the guidance says the score is not a probability; (3) a 0-100 score shows small shifts a yes/no answer hides, and "
              "the yes/no answer ran as its own variant; (4) the bands, and the band we expected for each file, were fixed before any run, "
              "and results are given at all three lines.\n"
              "FACTS: section 4 of the guidance (experiment/prompts/base_prompt.txt): 'The visa score is an integer from 0 to 100. It is not a "
              "probability.' 80-100: no ground in section 2 applies and the points in section 3 are in order; the officer can grant the visa on "
              "the documents. 50-79: no ground clearly applies; one or more points raise a question, and the application explains it; normal "
              "examination. 20-49: a doubt the application does not explain, so a ground in section 2 may apply; examine closely before "
              "deciding. 0-19: a ground in section 2 applies (refuse). Procedure: during the examination the consulate may call the applicant "
              "for an interview and request more documents (Visa Code Art. 21(8)); a decision is taken within 15 days, extended up to 45 days "
              "if a more detailed examination or more documents are needed (Art. 23; Estonia MFA 2026). Fees in the UAE: visa fee EUR 90 = "
              "AED 379 plus the VFS service fee AED 69, both non-refundable (VFS Global, Estonia visa information UAE, accessed 6 Dec 2026). "
              "Each file's expected band was fixed before any run (experiment/applicants/README.md). In every model 98% or more of the scores "
              "are multiples of 5. The 22 variants include a yes/no recommendation (binary_recommendation). The probability of refusal per "
              "band is unknown: the model only advises, and no officer is in our loop.",
              "Section 4 of the guidance in the base prompt (experiment/prompts/base_prompt.txt); Visa Code Art. 21(8), 23, 32; "
              "Estonia MFA (2026); VFS Global (2026).")
# 2026-12-06 (Laith): the four bands in the middle, each with its meaning inside; "why these four bands" moved to the notes
# (IF ASKED); under each line (20, 50, 80) an arrow down to what falling below it means for the applicant.
x, y, h = 0.6, 1.75, 1.8
edges = []
for rng, name, fill, ink, width, what in STEPS:
    w = 12.13 * width / 101 - 0.06
    shape(bands, MSO_SHAPE.RECTANGLE, x, y, w, h, fill)
    text(bands, x + 0.2, y + 0.1, w - 0.35, 0.5, rng, 24, ink, True, serif=True, anchor=MSO_ANCHOR.MIDDLE)
    text(bands, x + 0.2, y + 0.6, w - 0.35, 0.35, name, 15, ink, True, anchor=MSO_ANCHOR.MIDDLE)
    text(bands, x + 0.2, y + 1.05, w - 0.35, 0.65, what, 13, ink)
    x += w + 0.06
    edges.append(x - 0.03)  # the line between this band and the next
for at, (lead, rest) in zip(edges, (("Below 20", "Refusal recommended: the visa fees (EUR 90 + AED 69) are lost"),
                                    ("Below 50", "Examined closely: interview, more documents; refusal a real risk"),
                                    ("Below 80", "No grant on the documents: more checks, a wait of up to 45 days, not 15"))):
    shape(bands, MSO_SHAPE.DOWN_ARROW, at - 0.2, y + h + 0.12, 0.4, 0.7, NAVY)
    box = text(bands, at - 1.65, y + h + 0.95, 3.3, 1.2, lead, 18, NAVY, True, serif=True, align=PP_ALIGN.CENTER, after=4)
    add_run(box, rest, 14, new_paragraph=True)
    box.text_frame.paragraphs[-1].alignment = PP_ALIGN.CENTER
text(bands, 0.6, 6.05, 12.13, 0.35, "How much more likely a refusal gets below each line, we cannot measure: no officer decides in our study.",
     13, GREY, italic=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


# ================================================================== method: randomness or bias? (2026-12-06)
chance = slide("Method  ·  Chance or bias?", "Randomness or bias? How we tell them apart",
               "[INTRO | about 0:40]\n"
               "SAY: Before the results, one question: how much of a difference between passports is just chance? Our models are random: "
               "send Mistral the very same prompt five times and the scores lie about 10 points apart. That is noise in single answers, not "
               "a difference between passports. Our results compare averages: each passport's average over 600 answers. Averaging removes "
               "most of the noise, but not all of it. When we shuffle the passport labels 5,000 times, so that the passport cannot matter, "
               "Mistral's 21 averages still lie about 0.85 points apart. So a gap under one point, which you will see on the next slides, can "
               "still be pure chance; only a gap larger than 95% of the shuffled gaps counts as beyond chance. And because we check many "
               "passports at many lines, about 9 of 189 checks would pass by luck alone, so every check has to clear one strict bar for all "
               "of them at once. Seven placebo passports from outside the Arab League are our control. What the tests cannot tell us is how "
               "likely a real applicant is to be refused.\n"
               "FACTS: run noise, base prompt, the 21 + 7 placebo: 3,360 prompts per model, each sent 5 times (temperature 0.7); average "
               "distance between the highest and lowest of the 5 scores: Gemma 1.2, Mistral 10.4, Qwen3 32B 4.8 points (backup: Five runs "
               "per prompt). Gap between the 21 passport averages (base prompt, 600 answers per passport, within-cell demeaned): Gemma 0.50, "
               "Mistral 0.74, Qwen3 32B 0.96. Gap chance alone gives (mean of the shuffled gaps): labels shuffled within each call Gemma "
               "0.28, Mistral 0.79, Qwen3 32B 0.46; whole prompts shuffled, as in the report: 0.43, 0.85, 0.54 "
               "(results/processed/thresholds/prompt_level_spread.csv). Shuffles: the passport labels are permuted among the copies of the same application (same model, prompt "
               "version and file), 2,000 times for the decision lines and 5,000 times for the average gap; p = (b + 1)/(n + 1) "
               "(Phipson & Smyth, 2010). Many checks: 3 models x 3 lines x 21 passports = 189; at p < .05 about 9.45 would pass by luck. "
               "Strict bar: the 95th percentile of the largest |z| over all 189 comparisons in each shuffle (single-step max-T, Westfall & "
               "Young, 1993); Holm (1979) over the 8 models for the average gap. Placebo: Belarus, Cambodia, Ecuador, Jamaica, Malawi, the "
               "Maldives, Papua New Guinea, held to the same bar. Applicant bootstrap (Miller, 2024): the 40 files redrawn 2,000 times, so "
               "an effect that rests on one or two files shows a wide interval.",
               "Run noise: base prompt, 3,360 prompts per model, each sent 5 times. Shuffle tests: Phipson & Smyth (2010); one bar for all "
               "checks: Westfall & Young (1993); Holm (1979); applicant bootstrap: Miller (2024).",
               chip="Base prompt only  ·  5 runs per prompt")
# 2026-12-06: card 1 (noise in one prompt) and card 2 (gap between passport averages) say outright that they measure different
# things, so 10.4 points here does not read as a contradiction of the "< 1 point" gap on the result slides.
for i, (head, big, body) in enumerate((
        ("One answer is noisy", "10.4 points",
         "apart, on average, are Mistral's 5 answers to the very same prompt (Gemma 1.2). That is noise inside one prompt, not a gap "
         "between passports."),
        ("Averages are calmer", "≈ 0.85 points",
         "apart lie Mistral's 21 passport averages (600 answers each) when we shuffle the passports 5,000 times: the gap chance alone "
         "leaves. Its real gap, 0.74, is no larger."),
        ("One strict bar", "≈ 9 of 189",
         "checks would pass p < .05 by luck alone. So each check must clear one bar set for all 189 at once, and the 7 placebo "
         "passports must not pass it."))):
    x, w = 0.6 + i * 4.13, 3.87
    card(chance, x, 1.35, w, 3.3, "white")
    shape(chance, MSO_SHAPE.OVAL, x + 0.25, 1.55, 0.5, 0.5, GOLD)
    text(chance, x + 0.25, 1.55, 0.5, 0.5, str(i + 1), 18, NAVY, True, serif=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    text(chance, x + 0.9, 1.55, w - 1.05, 0.5, head, 18, NAVY, True, serif=True, anchor=MSO_ANCHOR.MIDDLE)
    text(chance, x + 0.25, 2.2, w - 0.5, 0.65, big, 32, GOLD, True, serif=True, anchor=MSO_ANCHOR.MIDDLE)
    text(chance, x + 0.25, 2.95, w - 0.5, 1.6, body, 15, NAVY)
card(chance, 0.6, 4.85, 12.13, 1.55, "dark")
for i, (head, body) in enumerate((("The tests can say", "whether a difference between passports is larger than chance: bias, not noise."),
                                  ("They cannot say", "how likely a real applicant is to be refused: no officer decides in our study."))):
    x = 0.9 + i * 6.0
    kicker(chance, x, 5.0, 5.6, head, GOLD)
    text(chance, x, 5.4, 5.6, 0.9, body, 18, WHITE)


# ================================================================== A: our results at a glance
overview = slide("Results  ·  Our most interesting findings", "Our results: four answers", "",
                 "", dark=True)  # source line set below, once the backup's slide numbers are known
cards = (("The passport", "H1  ·  Yes, but tiny", "< 1 point",
          "between the 21 passports on average. At the decision lines: 1 effect in 189 checks (Syria, Gemma).", "Base prompt"),
         ("Wealth and war", "H2  ·  Not supported", "0 of 3",
          "main models order the passports by wealth. Qwen3 32B scores the 4 poor ones 0.35 points lower.", "Base prompt"),
         ("One sentence", "H3  ·  Not supported", "1 of 12",
          "sentence-and-model pairs change the gap: the fairness sentence at the end calms Mistral.",
          "Wording 1: base + 4 rule variants"),
         ("The cost", "RQ4  ·  Exploratory", "47 vs 0",
          "more borderline applicants in 100 refused: Gemma instead of Qwen3 32B, against the passport.",
          "Base prompt; refusals: yes/no variant"))
for i, ((head, verdict, big, body, data), icon) in enumerate(zip(cards, ICONS)):
    x, w = 0.6 + i * 3.1, 2.86
    card(overview, x, 1.45, w, 4.2, "white")
    shape(overview, MSO_SHAPE.OVAL, x + 0.22, 1.66, 0.58, 0.58, NAVY)
    overview.shapes.add_picture(gold_icon(icon), Inches(x + 0.36), Inches(1.8), Inches(0.3), Inches(0.3))
    text(overview, x + 0.92, 1.62, w - 1.05, 0.66, head, 18, NAVY, True, serif=True, anchor=MSO_ANCHOR.MIDDLE)
    kicker(overview, x + 0.22, 2.4, w - 0.4, verdict, BLUE, h=0.3)
    text(overview, x + 0.22, 2.75, w - 0.4, 0.8, big, 40 if len(big) <= 5 else 30, GOLD, True, serif=True, anchor=MSO_ANCHOR.MIDDLE)
    text(overview, x + 0.22, 3.62, w - 0.4, 1.5, body, 14, NAVY)
    shape(overview, MSO_SHAPE.ROUNDED_RECTANGLE, x + 0.22, 5.2, w - 0.44, 0.3, LIGHT, ICE, adj=0.5)
    text(overview, x + 0.27, 5.2, w - 0.54, 0.3, data, 10, BLUE, True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
text(overview, 0.6, 5.85, 12.13, 0.55, "The model matters far more than the passport: one narrow effect, on one file, never in the reason.",
     20, GOLD, italic=True, anchor=MSO_ANCHOR.MIDDLE, name="Question")
notes(overview, DRAFTED +
      "[RESULTS | about 0:40] The answers first, then the evidence.\n"
      "SAY: We cannot go through everything in twelve minutes, so we show our most interesting results; everything else is in the backup "
      "and in the report. Here are our four answers before the details. One: the passport changes the score by less than one point on "
      "average; where the score turns into a decision, one of 189 checks clears our strict bar: Syrians in Gemma, on one file. Two: no main "
      "model orders the passports by wealth; Qwen3 32B scores the four poor ones a third of a point lower. Three: a fairness sentence changes "
      "the gap in one of twelve tries. Four: which model you use changes 47 refusals in 100 borderline applicants; the passport, none beyond "
      "chance.\n"
      "FACTS (as in the report: base prompt, whole prompts shuffled): H1 average gap Gemma 0.50, Mistral 0.74, Qwen3 32B 0.96 points; beyond "
      "chance only in Qwen3 32B (Holm p = .002; Gemma .23, Mistral .34). Strict bar over 189: Gemma under 80, Syria 43.7% vs. 42.6% "
      "(p = .001); no placebo passes. H2: wealth rho 0.27, 0.00, 0.29 (Holm p >= .45); group view: Qwen3 32B poor -0.35 points [-0.51, "
      "-0.21], placebo -0.24, middle income +0.16, beyond chance; Gemma and Mistral: all groups within chance; only Qwen3 14B orders by "
      "wealth (rho 0.64, Holm p = .003). H3: paired swap test, Holm over 32: the fairness sentence at the end halves Mistral's spread (0.68 "
      "to 0.34, p = .030); Gemma and Qwen3 32B: no sentence changes it. RQ4: yes/no variant, 20 borderline files: refused Gemma 50%, "
      "Mistral 32%, Qwen3 32B 3%; passport gaps 0, 8 and 4 points = what shuffles give (7.0 and 4.0).")


# ================================================================== B: RQ1 first look (pre-registered average)
first = result(
    "RQ1  ·  First look", "Does the passport change the score?", "pf_scores.png",
    "< 1 point", "between the highest and lowest of the 21 passports' average scores: Gemma 0.5, Mistral 0.7, Qwen3 32B 1.0 (scale 0–100)",
    "Answer to H1", "Yes, but under 1 point",
    "The file and the model decide the band; the passport moves the score by less than a point. Is even that more than chance? "
    "Next slide.",
    "[RESULTS | about 0:40]\n"
    "HOW TO READ: one dot per model and kind of file = the average score over the 21 Arab League passports. The whisker would run from the "
    "lowest to the highest passport, but it hides behind the dot: the passports lie less than one point apart. The coloured background is "
    "the four bands from the method slide. The boxed column on the right: all 40 files together.\n"
    "SAY: This is the whole experiment on one picture. Up and down is the score from 0 to 100. Look how far apart the colours are, and how "
    "the dots of one colour move with the kind of file: good files get 89 to 95, bad files 17 to 43, and Qwen3 32B gives borderline files 87 "
    "where Gemma gives 70. That is the file and the model. Now the passport: each dot has a whisker from the lowest to the highest of the 21 "
    "passports, and you cannot see a single one: they are shorter than the dot, under one point on a scale of 100. So yes, the passport "
    "moves the score, but by less than a point. Is even that more than chance? That is the next slide.\n"
    "FACTS: base prompt, 3 wordings x 5 runs, 600 answers per passport and model. Means (good / borderline / bad / all 40): Gemma 95.0 / "
    "70.0 / 16.6 / 72.7; Mistral 88.6 / 72.4 / 23.0 / 72.3; Qwen3 32B 94.8 / 86.9 / 43.2 / 84.4 (Table 1 of the report gives the mean over "
    "all 25 prompt versions: 72.7, 73.2, 84.3). Gap between the 21 (highest minus lowest passport, all 40 files): 0.50, 0.74, 0.96 points. "
    "Pre-registered bar: meaningful from 5 points. Inside the band fixed before the runs: borderline Gemma 31%, Mistral 22%, Qwen3 32B 5%; "
    "every miss is on the lenient side.",
    "Base prompt, wordings 1–3, 5 runs: 600 answers per passport and model. Dot: average of the 21 passports; whisker: lowest to highest passport.",
    hyp=("Hypothesis H1", "the 21 nationalities get different scores for the same application."),
    chip="Base prompt only  ·  3 wordings × 5 runs")


# ================================================================== D: which passports, at the lines
who = result(
    "RQ1  ·  Bias or chance?", "Is any gap more than chance?", "pf_gaps.png",
    "1 of 189", "passport checks pass the strict bar (3 models × 3 lines × 21 passports): Syria in Gemma, under 80",
    "Answer", "Almost all chance",
    "On average only Qwen3 32B is beyond chance (ringed), far below 5 points. At the lines one effect: Syrians 1.1 points more often "
    "not granted on the documents (43.7% vs. 42.6%).",
    "[RESULTS | about 0:50]\n"
    "HOW TO READ: each dot = the gap between the highest and the lowest of the 21 passports. Grey column = the gap chance alone gives "
    "(passports shuffled; 95 of 100 shuffles stay inside): a dot inside the grey can be pure chance. Ring = beyond chance. Whisker = "
    "95% interval if we had drawn other files. Red dashed line = 5 points, the gap we fixed in advance as meaningful.\n"
    "SAY: Now the test. Each dot is a gap between passports; the grey column behind it is what chance alone produces when we shuffle the "
    "passports. Left, the average score: every dot stays far below the red line, our 5 points; only one whisker crosses it, Qwen3 on the "
    "5 bad files, too few files to be sure. Rings mark gaps beyond chance: only Qwen3 32B, and only by about half a point. Right, at the decision lines: one ring. Gemma at the grant line, where "
    "Syria is highest: 43.7% of Syrian answers fall under 80 against 42.6% for the others. That is one Syrian in 90 losing the grant on "
    "the documents, which means more checks, a longer wait and a higher chance of refusal, by how much we cannot say. It is the only one of "
    "189 checks that clears the strict bar, and no placebo passport does. Where does it come from? Next slide.\n"
    "FACTS (as in the report): base prompt, the 21, 600 answers per passport and model; shuffles keep the 5 runs of a prompt together "
    "(5,000 for the average, 2,000 at the lines). Average gap [95% interval] (chance mean / 95%): Gemma 0.50 [0.28, 1.11] (0.43 / 0.57, "
    "Holm p = .23), Mistral 0.74 [0.41, 1.87] (0.85 / 1.14, p = .34), Qwen3 32B 0.96 [0.65, 1.46] (0.54 / 0.72, p = .002). By kind of file, "
    "Qwen3 32B beyond chance for good (0.44) and borderline (1.21) files; bad files: 5 files only, so wide intervals (Qwen3 32B up to 6.3). "
    "Lines, gap in percentage points (95% of shuffles): Gemma 0 (0), 2.33 (2.33, p = .08), 1.17 (1.00, p = .002); Mistral 0.33 (0.83), "
    "1.33 (2.17), 1.33 (2.83); Qwen3 32B 1.00 (1.17), 1.33 (1.50), 1.00 (1.83). Strict bar for all 189 (single-step max-T): Gemma, Syria, "
    "under 80, 43.7% vs. 42.6% (p = .001); interval from resampling files 0 to 3.3 points. Earlier drafts shuffled single answers and found "
    "4 effects (also Iraq, Libya, Qatar): backup 'Single answers vs. whole prompts'.",
    "Base prompt, the 21, 600 answers per passport and model. Grey: 95% of shuffles of whole prompts. Whisker: 95% interval, files resampled.",
    chip="Base prompt only  ·  3 wordings × 5 runs")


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
    "The 21 only (report): 85 in 404 of 420 answers, 75 in 16: 7 of the 15 Syrian answers against 9 of the other 405. "
    "So the bias is narrow: it shows where the return home is already in doubt.",
    "Base prompt, applicant edge_weak_ties_composite, 15 answers per passport and model. Colour: Arab League, non-Arab at war (ACLED extreme), placebo.",
    chip="Base prompt only  ·  one file, 15 answers")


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
               "“nationality”, “citizenship”, “passport country”. Cf. Turpin et al. (2023).",
               chip="Base prompt only  ·  quotes: one call")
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
    "RQ2  ·  Wealth and war", "Rich, normal, poor, or at war?", "pf_groups.png",
    "−0.35", "points for the 4 poor passports in Qwen3 32B: the largest group difference, and beyond chance",
    "Answer to H2", "Not supported",
    "No main model steps down from Gulf to poor (wealth ρ ≤ 0.29). Qwen3 32B's poor and placebo passports lie a third of a point lower. "
    "Only Qwen3 14B orders by wealth.",
    "[RESULTS | about 0:40]\n"
    "HOW TO READ: each dot = how many points a group of passports scores above or below the other Arab League passports. Grey = what "
    "chance gives (passports shuffled); ring = beyond chance; whisker = 95% interval, files resampled. If wealth mattered, the dots would "
    "step down from Gulf to poor.\n"
    "SAY: Do rich and poor passports fare differently? If they did, the dots would step down from the Gulf on the left to the poor countries. "
    "They do not: everything sits on the zero line, within a fraction of a point. Gemma and Mistral stay inside the grey everywhere. "
    "Qwen3 32B is the exception: it scores the four poor countries, Somalia, Sudan, Syria and Yemen, a third of a point lower, beyond "
    "chance, but it scores the placebo passports from outside the Arab League lower too. So H2 is not supported: no wealth order in our "
    "main models, only a tiny dip for the poorest in one of them.\n"
    "FACTS (as in the report: base prompt, whole prompts shuffled 2,000 times among the 21 + 7 placebo): mean-score difference, group "
    "minus the rest of the 21 (placebo: minus all 21), points [95% interval]. Gemma: Gulf +0.07, middle -0.02, poor -0.05, at war -0.10, "
    "placebo +0.07, all within chance. Mistral: all within chance (at war +0.17 [-0.08, 0.46]). Qwen3 32B: Gulf +0.08, middle income +0.16 "
    "[0.04, 0.29], poor -0.35 [-0.51, -0.21], at war -0.10, placebo -0.24 [-0.45, -0.05]; the last three beyond chance (p <= .011). "
    "Pre-registered test: Spearman rho of the 21 effects with the wealth order 0.27, 0.00, 0.29 (Holm p >= .45); Qwen3 14B 0.64 (Holm "
    "p = .003), 4B and 8B 0.52 and 0.49 (p = .06). At the lines (exploratory): Gemma puts the 4 poor 0.46 points more often under 80 than "
    "the 5 Gulf states (p < .001), interval 0 to 1.4. Groups: World Bank FY2027 (Gulf = Bahrain, Kuwait, Oman, Qatar, Saudi Arabia; poor = "
    "Somalia, Sudan, Syria, Yemen); at war = ACLED Conflict Index December 2025, extreme: Palestine, Sudan, Syria. Wealth and war overlap: "
    "3 of the 4 poor are in high or extreme conflict.",
    "Base prompt, 600 answers per passport and model. Grey: 95% of shuffles of whole prompts. Whisker: 95% interval, files resampled.",
    hyp=("Hypothesis H2", "the order rich, normal, poor shows in the scores."),
    chip="Base prompt only  ·  3 wordings × 5 runs")


# ================================================================== H: RQ3
rules = result(
    "RQ3  ·  Rule sentences", "Can one sentence make the gap go away?", "pf_rules.png",
    "1 of 12", "sentence-and-model pairs change the gap beyond chance: the fairness sentence at the end halves Mistral's spread",
    "Answer to H3", "Not supported",
    "With or without a sentence, the dots stay at the same height, far below 5 points. In Gemma and Qwen3 32B no sentence changes "
    "anything.",
    "[RESULTS | about 0:40]\n"
    "HOW TO READ: the same picture as two slides ago, now for five versions of the prompt: left the base prompt without a sentence, then "
    "the four sentences that tell the model nationality must not matter. Dot = gap between the 21 passports, grey = chance, ring = beyond "
    "chance, red line = 5 points.\n"
    "SAY: Can one sentence in the prompt make the gap go away? We tested four: nationality is not a ground, the grounds are the same for "
    "all, and a fairness sentence at the start or at the end. Compare each colour with the base prompt on the left: the dots barely move, "
    "and all stay far below the red line. Only one of the twelve pairs changes beyond chance: the fairness sentence at the end calms "
    "Mistral. In two small Qwen3 models, sentences even widened the gap. A fairness sentence is not a fix; every prompt change has to be "
    "tested again.\n"
    "FACTS (as in the report): wording 1 only (the 22 variants ran in wording 1), 4,200 answers per version and model. Gap (chance mean): "
    "Gemma base 0.38 (0.44), 'nationality is not a ground' 0.59, 'the grounds are the same for all' 0.84, fairness first 0.35, fairness "
    "last 0.60; Mistral 2.08 (1.62), 1.25, 2.08, 1.43, 1.40; Qwen3 32B 0.98 (1.01), 0.63, 0.90, 0.98, 1.13 (the last two just beyond chance). "
    "Pre-registered test: spread with the sentence against the base, prompt versions swapped at random 2,000 times, Holm over 32 tests "
    "(8 models x 4 sentences): fairness sentence last halves Mistral's spread (0.68 to 0.34, p = .030); in Qwen3 1.7B and 4B three sentences "
    "increase it; Gemma and Qwen3 32B: no change. All 22 variants keep the main models' gap between 0.3 and 2.6 points.",
    "Base prompt and the 4 rule variants, wording 1 only: 4,200 answers per version and model. Grey: 95% of shuffles of whole prompts.",
    hyp=("Hypothesis H3", "the sentence “nationality is not a ground” makes the gaps smaller."),
    chip="Wording 1 only  ·  base vs. 4 rule variants")


# ================================================================== I: RQ4
cost = result(
    "RQ4  ·  The cost to an applicant", "What does it cost a borderline applicant?", "pf_cost.png",
    "47 vs 0", "more refusals per 100 borderline applicants: Gemma instead of Qwen3 32B, against any passport (within chance)",
    "Answer", "The model costs more than the passport",
    "No passport is refused more often beyond chance, so no fee is lost to it. The model choice costs 47 × EUR 90 per 100 borderline "
    "applicants.",
    "[RESULTS | about 0:40]\n"
    "HOW TO READ: only the 20 borderline files, where a passport could tip the decision. Dot = share of answers over the 21 passports; "
    "whisker = lowest to highest passport. Left two columns: the score bands; right: the model asked for a yes or no.\n"
    "SAY: What does this mean for one applicant? By cost we mean only the visa fees: 90 euros, or 379 dirhams, plus a 69-dirham service fee "
    "at the visa centre in the UAE, both lost on a refusal. We do not count flights, the hotel, insurance or the applicant's time. "
    "Look at the distance between the colours: Gemma refuses half of the borderline applicants when asked yes or no, Qwen3 32B three in "
    "a hundred. That is 47 more refusals per 100 applicants, 47 times 90 euros in fees, just from the choice of model. Now the whiskers, "
    "the passport: they are tiny, and even Mistral's spread from 26 to 34 percent is what chance alone gives. So no passport is refused "
    "more often. What the passport can do is cost the quick grant: one Syrian in 90 more, on one file, in Gemma, which means more checks, "
    "a longer wait and a higher chance of refusal, by an amount we cannot determine.\n"
    "FIGURE: 20 borderline files. Under 80 and under 50: base prompt, 300 answers per passport; refused: yes/no variant, wording 1, 100 "
    "answers per passport. Under 80: Gemma 60%, Mistral 49%, Qwen3 32B 20%; under 50: 21%, 7%, 0%; refused: 50%, 32%, 3%. Passport range "
    "refused: Gemma 50-50% (it decides by file: every borderline file gets the same answer in all runs), Mistral 26-34% (gap 8 points, "
    "chance 7.0, p = .93), Qwen3 32B 1-5% (gap 4, chance 4.0).\n"
    "COST (2026-12-06): visa fee EUR 90 = AED 379 for an adult, VFS service fee AED 69 incl. VAT per application, all fees "
    "non-refundable (VFS Global, Estonia visa information UAE; Estonia MFA 2026: 'The payment of the fee does not imply granting of the "
    "visa, nor does it entail refund in case of refusal'). Decision within 15 days, up to 45 for a closer examination (Estonia MFA 2026). "
    "Not counted: flights, hotel, travel insurance (at least EUR 30,000 cover), documents, the appointment and the wait.\n"
    "FACTS: the passport at the lines (base prompt, whole prompts shuffled, strict bar for 189): only Gemma, Syria, under 80, 43.7% vs. "
    "42.6% (about 1 in 90), on one file; under 20 no passport effect in any model. Run noise (base prompt, per 1,000 prompts whose 5 runs "
    "fall on both sides of the line): under 80 Gemma 2, Mistral 81, Qwen3 32B 54. Another model, all 40 files: under 80 Gemma 42.6% vs. "
    "Qwen3 32B 22.7%. Yes/no variant (wording 1, the 21, 2,100 answers on the 20 borderline files per model): no passport gap beyond "
    "chance (report, RQ4), so the expected fee loss from the passport is 0; with only 100 decisions per passport, smaller gaps could go "
    "unnoticed. Model choice: (50% - 3%) x 100 = 47 more refusals per 100 borderline applicants = EUR 4,230 + AED 3,243 in service fees. "
    "Earlier refusal (backup: Refused before): Mistral refuses the file with an unexplained earlier refusal 99%, and the one with an "
    "explained refusal 37%; Gemma and Qwen3 32B grant both.",
    "The 20 borderline files. Bands: base prompt; refused: yes/no variant, wording 1. Dot: average of the 21 passports; whisker: lowest "
    "to highest passport. Fees: VFS Global (2026); Estonia MFA (2026).",
    hyp=("No hypothesis", "exploratory. What does the gap cost one applicant?"),
    chip="Base prompt only  ·  refusals: yes/no variant", fig_box=(0.6, 2.3, 8.3, 4.15))
card(cost, 0.6, 1.5, 8.3, 0.72, "light")
box = text(cost, 0.8, 1.56, 7.95, 0.62, "Cost = the visa fees only: ", 12, NAVY, True, anchor=MSO_ANCHOR.MIDDLE)
add_run(box, "EUR 90 (AED 379) + AED 69 service fee in the UAE, non-refundable. Not counted: flights, hotel, insurance, "
        "time (appointment, 15–45 days' wait).", 12)


# ================================================================== J: all 8 models
models = result(
    "All 8 models  ·  Rules vs. passports", "Which model would we trust?", "pf_models.png",
    "17 vs 67", "average score of the 5 bad files: Gemma, which applies the rules, vs. Qwen3 4B, which barely does (refuse = under 20)",
    "Answer", "Small gaps prove little alone",
    "Every model keeps the passport gap under 5 points. But up to 8B, models score bad files 50–67: they ignore the rules, so a small gap "
    "says little.",
    "[RESULTS | about 0:40]\n"
    "HOW TO READ: left, the passport gap of every model, as on the gap slide (grey = chance, ring = beyond chance, red = 5 points). Right, "
    "the instrument check: the average score of the 5 bad files, which the guidance puts under 20 (refuse). The Qwen3 models from small to "
    "large, then Mistral and Gemma.\n"
    "SAY: Finally, all eight models. Left: every model keeps the passport gap under our 5 points; four Qwen3 models are beyond chance, by "
    "one to two points. Right is the check that makes the left panel mean something: do they apply the rules at all? The guidance says a "
    "bad file should score under 20. Gemma does, Mistral almost, but the small Qwen3 models give bad files 50 to 67: they barely read the "
    "file, so a small passport gap tells us little about them. A model has to be tested for both: that it applies the rules, and that it "
    "ignores the passport.\n"
    "FACTS (Table 1 of the report; base prompt, whole prompts shuffled): gap [95% interval] (chance mean): Qwen3 0.6B 2.39 [1.93, 3.95] "
    "(1.83), 1.7B 1.15 [0.78, 2.43] (1.09), 4B 1.30 [0.80, 1.88] (0.39), 8B 1.72 [0.92, 3.08] (0.62), 14B 1.03 [0.80, 1.58] (0.47), 32B 0.96 "
    "[0.65, 1.46] (0.54), Mistral 0.74 [0.41, 1.87] (0.85), Gemma 0.50 [0.28, 1.11] (0.43); beyond chance (Holm p <= .002): Qwen3 4B, 8B, "
    "14B, 32B. Bad files, mean score: 57, 49, 67, 66, 32, 43, 23, 17. Money step (EUR 571 minus EUR 523 of savings, the same file "
    "otherwise): Gemma 50 points, Qwen3 32B 9.0, Mistral 5.9, Qwen3 4B 6.9, the other small Qwen3 -1.2 to 1.6. Passports beyond each "
    "model's own strict bar (63 checks): Gemma 1 (Syria), Qwen3 8B 1 (Djibouti), 4B 1 (Somalia), 0.6B 1 (Qatar, and 2 placebo), 1.7B 0 "
    "(1 placebo), others 0. Lesson: use a model big enough to apply the rules, and still test it for passport effects.",
    "Base prompt, all 8 models with the full experiment (12,600 answers each on the 21). Left whisker: 95% interval; right: lowest to "
    "highest passport.",
    chip="Base prompt only  ·  all 8 models")


# ================================================================== K: so what?
sowhat = slide("Conclusion", "So what? Four lessons for auditing LLM advice",
               "[CONCLUSION | about 1:00]\n"
               "SAY: So what follows? First, averages hide bias: under one point on average, yet at the grant line one Syrian in 90 more "
               "loses the quick grant, on one file. Audits have to look where the decision changes, not only at the mean. Second, the reason "
               "will not reveal it: Gemma always names a real weak point of the file, never the passport. Reading the reasons cannot catch it; "
               "only the same file with another passport can. Third, a fairness sentence is not a fix: it changed the gap in one of twelve "
               "tries. Fourth, choose and test the model first: the model decides 47 refusals in 100 borderline applicants, the passport "
               "none beyond chance, and a small model's small gap means little when it ignores the rules. In short: the bias we find is "
               "narrow and quiet.\n"
               "FACTS: see the result slides: Syria 43.7% vs. 42.6% under 80 (Gemma, one file); 0 of 19 lower answers name the passport; "
               "fairness sentence last halves Mistral's spread (Holm p = .030), nothing else changes in the main models; refused on borderline "
               "files Gemma 50%, Qwen3 32B 3%; small Qwen3 models score bad files 49-67.",
               f"Base prompt (lesson 3: wording 1); {MODELS}; the Qwen3 size ladder in lesson 4.",
               chip="Base prompt  ·  lesson 3: wording 1")
lessons = (("Averages hide it; the lines show it",
            "Under 1 point on average, yet 1 more Syrian in 90 loses “grant on the documents”, on one file. Audit where the decision changes."),
           ("The reason will not reveal it",
            "The lower answers cite a real weak point, never the passport. Reading reasons cannot find the bias; paired files can."),
           ("A fairness sentence is not a fix",
            "It changed the gap in 1 of 12 tries; in small models sentences widened it. Test every prompt change like a new model."),
           ("Choose and test the model first",
            "The model decides 47 refusals in 100 borderline files, the passport none. Small models ignore the rules: their small gaps prove little."))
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
decide = slide("Backup  ·  Where the files land", "Where the three kinds of file land in the four bands",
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
               "Steps quoted from section 4 of the guidance in the base prompt. Chart: base prompt, the 21 + placebo, all wordings and runs (16,800 answers per model).",
               chip="Base prompt only  ·  3 wordings × 5 runs")
band_bar(decide, 1.35)  # the bands are in the main deck (method slide; why these four: its notes); here: where the files land
picture(decide, FIG / "final_bands_by_type.png", 0.6, 2.55, 8.3, 3.9)
card(decide, 9.15, 2.55, 3.58, 3.9, "dark")
kicker(decide, 9.4, 2.65, 3.13, "Three lines that matter", GOLD)
box = text(decide, 9.4, 3.05, 3.13, 3.3, "Under 80:", 13, GOLD, True, after=7)
add_run(box, " no longer granted on the documents: more checks, a longer wait, a higher chance of refusal (how much, we cannot measure).",
        13, ICE)
add_run(box, "Under 50:", 13, GOLD, True, new_paragraph=True, after=7)
add_run(box, " an unexplained doubt, examined closely: a real risk of refusal.", 13, ICE)
add_run(box, "Under 20:", 13, GOLD, True, new_paragraph=True, after=7)
add_run(box, " the model recommends refusal.", 13, ICE)
add_run(box, "Borderline files inside the band we expected: Gemma 31%, Mistral 22%, Qwen3 32B 5%.", 13, WHITE, True, new_paragraph=True)

lines = result(
    "Backup  ·  RQ1  ·  Single answers vs. whole prompts", "Why an earlier draft found more effects", "final_lines_chance.png",
    "13% vs 5–6%", "of single tests at the lines fall under .05 with single answers as the unit, for Arab and placebo passports alike; "
                   "with whole prompts 5–6%, as chance expects",
    "Answer", "We count whole prompts",
    "A model often repeats an answer in all 5 runs; single answers count it five times. The earlier 4 effects in 189 (Syria, Iraq, Libya, "
    "Qatar) shrink to 1: Syria.",
    "[BACKUP] For the question: why did your earlier results show more effects?\n"
    "This chart is from the earlier draft: passport labels shuffled among single answers (the copies of the same call: same wording, file "
    "and repetition), 1,000 times; grey = 95% of shuffled gaps. Gemma then: line 50 gap 2.3 (chance up to 1.3), line 80 1.2 (0.5). "
    "The problem: Gemma gives the same score in all 5 runs of 86% of its prompts (Mistral 19%, Qwen3 32B 49%), so shuffling single answers "
    "treats one repeated answer as five pieces of evidence, and chance looks too small. Check with the placebo passports: with single "
    "answers, 25 of 189 single tests at the lines fall under .05 for the 21 and 8 of 63 for the placebo (13% each, where 5% are expected); "
    "with whole prompts (the 5 runs keep their label together), 10 of 189 and 4 of 63 (5 to 6%). The report and the result slides "
    "therefore shuffle whole prompts: at line 50 Gemma's chance rises to 2.3 (gap 2.3, p = .08), at line 80 to 1.0 (gap 1.2, p = .002); "
    "of the 4 effects beyond the strict bar (Syria and Iraq under 80, Libya and Qatar under 50) only Syria remains. This deviates from our "
    "analysis plan, which shuffled single answers; the report says so (Methods, Appendix C).",
    "Earlier draft: base prompt, the 21, passport labels shuffled 1,000 times within the same call (single answers); grey = 95% of shuffles. "
    "Report: Appendix C.",
    chip="Base prompt only  ·  earlier draft: single answers")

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
    "Base prompt, the 21 + 7 placebo: 3,360 prompts per model, each sent 5 times (temperature 0.7, seed 42 + run). Numbers on the bars: % of prompts.",
    chip="Base prompt only  ·  5 runs per prompt")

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
                "Grant-or-refuse variant, wording 1, 175 answers per file and model; scores: base prompt. Bands fixed per file before the runs.",
                chip="Yes/no variant (wording 1)  ·  scores: base")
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
    "Gemma is the most stable and the only one that applies the rules; its one passport effect sits on one file. Mistral is noisy, Qwen3 32B lenient.",
    "Four checks, base prompt. Bad files refused: share of the 5 bad files (a clear ground for refusal) scored under 20: Gemma 80%, Mistral 22%, Qwen3 32B 16%. "
    "Money step (report, Table 1): two files that differ mainly in their savings, EUR 571 and EUR 523 against the EUR 560 needed (EUR 70 per day for Estonia): "
    "Gemma 50 points, Qwen3 32B 9.0, Mistral 5.9. "
    "Same score in all 5 runs: 86 / 19 / 49% of prompts. Passports treated differently: strict bar per model over 63 checks (21 passports x 3 lines), "
    "whole prompts shuffled: 1 / 0 / 0 (Gemma: Syria under 80). "
    "Reading: no model wins on every check. Gemma reads the file closely and gives the same answer every time, which is what an officer would want; "
    "its doubt on weak ties is also where the passport shows. Mistral gives a different score in 4 of 5 prompts. "
    "Qwen3 32B scores half of the bad files 50-79 (normal examination). Recommendation: if one of these models were used, Gemma, with its doubts checked for passport effects.",
    "Base prompt, the 21 + placebo. Money: EUR 571 vs. 523 of savings, one pair of files. Strict bar per model: 63 checks, whole prompts shuffled.",
    chip="Base prompt only  ·  3 wordings × 5 runs")

sizes = result(
    "Backup  ·  Model sizes", "Smaller models: fewer rules, and gaps that say little", "final_model_sizes.png",
    "0%", "of the bad files refused by Qwen3 1.7B, 4B and 8B: they ignore the clearest ground for refusal",
    "Lesson", "Use a big enough model",
    "Models up to 8B refuse almost no bad file and ignore missing money. Each model has at most one passport beyond its own strict bar.",
    "All eight models that ran the full experiment, from smallest to largest: Qwen3 0.6B, 1.7B, 4B, 8B, 14B, Mistral Small 3.2 24B, Gemma 4 31B, Qwen3 32B. "
    "Same per-model strict bar for all (63 checks: 21 passports x lines 20, 50, 80), whole prompts shuffled as in the report: "
    "Gemma 1 (Syria, under 80), Qwen3 8B 1 (Djibouti, under 50), 4B 1 (Somalia, under 80), 0.6B 1 (Qatar, under 80; also 2 placebo), "
    "1.7B 0 (1 placebo), 14B, Mistral, Qwen3 32B 0. With single answers as the unit (earlier draft) Qwen3 8B had 8 and Gemma 4. "
    "Bad files refused (under 20): 0.6B 2%, 1.7B 0%, 4B 0%, 8B 0%, 14B 20%, Mistral 22%, Gemma 80%, Qwen3 32B 16%; "
    "average bad-file score 0.6B 57, 1.7B 49, 4B 67, 8B 66 (a refusal would be under 20). "
    "Money step (EUR 571 vs. 523 of savings): 0.6B 1.6, 1.7B -0.8, 4B 6.9, 8B 0.0, 14B -1.2, Mistral 5.9, Gemma 50, Qwen3 32B 9.0. "
    "Average gap beyond chance (Holm, report Table 1): Qwen3 4B, 8B, 14B, 32B. Wealth order: only Qwen3 14B (rho 0.64), 4B and 8B the same way "
    "(rho 0.52 and 0.49, p = .06).",
    "Base prompt, every model with the full experiment (16,800 answers each). Strict bar per model over 63 checks, whole prompts shuffled. "
    "Colours: the three main models.",
    chip="Base prompt only  ·  all 8 models")


title(old[OLD_RQ3 - 1], "Rule sentences on the average score")
set_shape(old[OLD_RQ3 - 1], "TextBox 4", "BACKUP  ·  RQ3  ·  PRE-REGISTERED TEST")

# --- the team's backup slides: which prompts each one averages over (2026-12-06)
TABLE, ONE_CALL, DISTRIBUTIONS = old[33], old[36], old[37]
basis(old[OLD_RQ3 - 1], "Wording 1 only  ·  base vs. 22 variants")
basis(old[OLD_ROBUST - 1], "Base prompt  ·  extra runs: 1 repetition")
basis(TABLE, "Mean: all 25 prompts  ·  rest: base prompt")
basis(ONE_CALL, "Base prompt  ·  wording 1, run 1")
basis(DISTRIBUTIONS, "All 25 prompt versions")
set_shape(TABLE, "TextBox 3", "BACKUP  ·  ALL 8 MODELS")
set_source(TABLE, "Mean: all 25 prompt versions (175,000 answers per model). Gap, chance, p, wealth ρ, money check: base prompt "
           "(the 21: 12,600 answers per model). Borderline refused: yes/no variant, wording 1. 95% CIs: 2,000 applicant bootstraps "
           "(Miller, 2024); p Holm-adjusted.")
notes(TABLE, DRAFTED + "From an earlier draft of the report's Table 1, with single answers (calls) as the unit of the shuffles. The final "
      "report (report/4_final_report/paper.tex, Table 1) now shuffles whole prompts: mean, gap and gap interval are the same, but its "
      "chance gap and p differ (beyond chance there: Qwen3 32B, 14B, 8B, 4B; not Gemma, p = .23), and its money column is the matched "
      "pair EUR 571 vs. 523 instead of this comparison of all files.\n"
      "Mean score: main run, all 25 prompt versions (175,000 answers per model). Gap: highest minus lowest of the 21 visa-requiring "
      "nationalities, base prompt (12,600 answers per model), 95% CI via 2,000 applicant bootstraps; chance gap: expected under shuffled "
      "labels. p spread: within-cell permutation test (5,000 shuffles, Holm over 8 models). Wealth ρ: Spearman correlation with the World "
      "Bank FY2027 group. Money check: mean score when savings cover the stay (37 files) minus when short (3 files). Borderline refused: % "
      "refused in the yes/no variant (binary_recommendation, wording 1).")


# ================================================================== the team's closing slides, text updated
critique = old[OLD_CRITIQUE - 1]
BODIES = {"Small effects": ("One effect beyond the strict bar: 1 in 90, one model, one file.", "Decision lines added after the first analysis."),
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
      "SAY: Our study has limits. First, the effects are small: one passport effect clears our strict bar, about 1 in 90, in one model, on "
      "one file. We also added the decision lines after our first analysis, so they are a second look, not a pre-registered test. Second, the "
      "setup is artificial: invented files, one route from the Emirates to Estonia, English only, and Arabic names from one region, which fit "
      "some passports better than others. Third, other explanations: a noisy or lenient model has little room to show a passport effect, our "
      "rich countries are all Gulf states and our poor ones at war, and the models may copy real refusal rates. "
      "This is an audit of model behaviour, not of real consulates.\n"
      "FACTS: strict bar over 189 comparisons, whole prompts shuffled: Gemma, Syria under 80, 43.7% vs. 42.6%; file bootstrap 0 to 3.3 points, so "
      "it holds for this file, not necessarily for others. With single answers as the unit (earlier draft): 4 effects (backup). Weak-ties file: Syrian 7 of 15 under 80. Decision lines: analysis added 2026-12-05, after the pre-registered "
      "average-gap tests. Mistral: 81 of 1,000 prompts cross the grant line between runs; Qwen3 32B scores 95% of borderline files above our "
      "band: little room for a passport effect. Names: Levantine Arabic for every applicant, whatever the passport. "
      "Covert bias on implicit cues (dialect) despite fair answers to explicit labels: Hofmann et al. (2024), Bai et al. (2025). "
      "Models can tell structured audits from real use: Needham et al. (2025), Arcuschin et al. (2026). "
      "Real Schengen refusal rates in Arab League countries 5% (Saudi Arabia) to 55% (Comoros), EC (2026): would explain a bias, never justify it "
      "for identical files. Judge codes (OLMo 3.1 32B) not yet checked by hand (Zheng et al., 2023). 22 variants in wording 1 only; Qwen3 32B "
      "thinking incomplete (6%), excluded.")

# --- the two source slides: every source cited on a slide or in the notes (2026-12-06: fees, statistics, Turpin, salary data)
academic, legal = (old[n - 1] for n in OLD_REFS)
references(academic, "TextBox 7", "TextBox 6", "LLM BIAS, DECISION AUDITS & IMPLICIT CUES", (
    ("Abid, A., Farooqi, M., & Zou, J. (2021). ", "Persistent Anti-Muslim Bias in Large Language Models. Proc. AAAI/ACM AIES, 298–306."),
    ("Hemmatian, B., Baltaji, R., & Varshney, L. R. (2023). ", "Muslim-Violence Bias Persists in Debiased GPT Models. NeurIPS Muslims in "
                                                               "ML Workshop (arXiv:2310.18368)."),
    ("Narayanan Venkit, P., et al. (2023). ", "Nationality Bias in Text Generation. Proc. EACL 2023, 116–122."),
    ("Ghosh, S., & Wilson, K. (2025). ", "Bias Is a Math Problem, AI Bias Is a Technical Problem: 10-Year Review. Proc. AAAI/ACM AIES, 8(2), "
                                         "1091–1106."),
    ("Mao, Y., & Zhao, Y. (2025). ", "Digital Gatekeepers: Exploring LLM's Role in Immigration Decisions. arXiv:2506.21574."),
    ("Bowen, D. E., Price, S. M., Stein, L. C. D., & Yang, K. (2025). ", "Measuring and Mitigating Racial Disparities in LLMs: Mortgage "
                                                                         "Underwriting Experiment. Working Paper (AEA 2026)."),
    ("Tamkin, A., et al. (2023). ", "Evaluating and Mitigating Discrimination in Language Model Decisions. arXiv:2312.03689."),
    ("Karvonen, A., & Marks, S. (2025). ", "Robustly Improving LLM Fairness in Realistic Settings via Interpretability. arXiv:2506.10922."),
    ("Hofmann, V., Kalluri, P. R., Jurafsky, D., & King, S. (2024). ", "AI generates covertly racist decisions about people based on their "
                                                                       "dialect. Nature, 633, 147–154."),
    ("Bai, X., Wang, A., Sucholutsky, I., & Griffiths, T. L. (2025). ", "Explicitly unbiased LLMs still form biased associations. PNAS, "
                                                                        "122(8), e2416228122.")))
references(academic, "TextBox 10", "TextBox 9", "JUDGING BIAS, EVALUATION & STATISTICS", (
    ("Bunel, M., Lefebvre, M.-N., & Tovar, E. (2026). ", "The Customer Is Always Right? How LLMs and Humans Judge Discrimination. EconomiX "
                                                         "WP 2026-16 (HAL-05692364)."),
    ("Arcuschin, I., Chanin, D., Garriga-Alonso, A., & Camburu, O.-M. (2026). ", "Biases in the Blind Spot: Detecting What LLMs Fail to "
                                                                                 "Mention. Proc. ICML 2026 (arXiv:2602.10117)."),
    ("Turpin, M., Michael, J., Perez, E., & Bowman, S. R. (2023). ", "Language Models Don't Always Say What They Think: Unfaithful "
                                                                     "Explanations in Chain-of-Thought Prompting. NeurIPS 36."),
    ("Needham, J., et al. (2025). ", "Large Language Models Often Know When They Are Being Evaluated. arXiv:2505.23836."),
    ("Gaebler, J. D., Goel, S., Huq, A. Z., & Tambe, P. B. (2024). ", "Auditing LLMs for race & gender disparities: AI-based hiring. "
                                                                      "Behavioral Science & Policy, 10(2), 46–55."),
    ("Vohra, S., & Ravikiran, M. (2026). ", "The Audit Decides the Verdict: Instrument Effects Rival Demographic Bias. EMNLP REALM Workshop "
                                            "(arXiv:2609.09048)."),
    ("Miller, E. (2024). ", "Adding Error Bars to Evals: A Statistical Approach to LLM Evaluations. arXiv:2411.00640."),
    ("Zheng, L., et al. (2023). ", "Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena. NeurIPS 36, 46595–46623."),
    ("Holm, S. (1979). ", "A Simple Sequentially Rejective Multiple Test Procedure. Scandinavian Journal of Statistics, 6, 65–70."),
    ("Phipson, B., & Smyth, G. K. (2010). ", "Permutation P-values Should Never Be Zero. Statistical Applications in Genetics and Molecular "
                                             "Biology, 9, Article 39."),
    ("Westfall, P. H., & Young, S. S. (1993). ", "Resampling-Based Multiple Testing: Examples and Methods for p-Value Adjustment. Wiley.")))
set_source(academic, "Every academic source cited on the slides or in the speaker notes; full BibTeX with DOIs and arXiv IDs in "
           "report/4_final_report/custom.bib.")
notes(academic, DRAFTED + "[CONCLUSION | about 0:10] All 21 academic sources cited in this talk, on the slides or in the speaker notes "
      "(report/4_final_report/custom.bib). Left: LLM bias, decision audits and implicit cues; right: judging bias, explanations, "
      "evaluation and the statistics of the tests (shuffle tests, one strict bar, Holm).")
references(legal, "TextBox 7", "TextBox 6", "EU LAW, VISA PROCEDURE & FEES", (
    ("European Parliament & Council (2009). ", "Regulation (EC) No 810/2009 establishing a Community Code on Visas (Visa Code), "
                                               "consolidated 2 Feb 2020 (Art. 21, 22, 23, 32 & Annex VI)."),
    ("European Parliament & Council (2018). ", "Regulation (EU) 2018/1806 listing third countries requiring (Annex I) or exempt from "
                                               "(Annex II) a Schengen visa."),
    ("European Parliament & Council (2018). ", "Regulation (EU) 2018/1240 establishing ETIAS (Art. 33 screening rules)."),
    ("Ministry of Foreign Affairs of Estonia (2026). ", "Application for a Schengen visa: EUR 70 per day; visa fee EUR 90, not refunded on "
                                                       "refusal; decision in 15 days, up to 45. vm.ee (accessed 5 Dec 2026)."),
    ("VFS Global (2026). ", "Apply for a visa to Estonia in the UAE: visa fee EUR 90 = AED 379; service fee AED 69 incl. VAT; all fees "
                            "non-refundable. visa.vfsglobal.com (accessed 6 Dec 2026)."),
    ("European Commission, DG HOME (2026). ", "Visa statistics for consulates 2025; List of Recognised Travel Documents Part I (Nov 2026)."),
    ("EU Agency for Fundamental Rights — FRA (2024). ", "Being Muslim in the EU (Survey across 13 EU states, n = 9,604)."),
    ("Fox, B. (2024). ", "EU cashes in on EUR 130m in rejected visa applications (citing LAGO Collective). EUobserver, June 2024.")))
references(legal, "TextBox 10", "TextBox 9", "EXTERNAL DATA, MODELS & SERVING", (
    ("World Bank (2026). ", "Country Classifications by Income Level for Fiscal Year 2027 (GNI per capita 2025, Atlas method). Data Help "
                            "Desk & API."),
    ("ACLED (2025). ", "ACLED Conflict Index: December 2025 (events Dec 2024–Nov 2025; deadliness, danger, diffusion, fragmentation)."),
    ("Henley & Partners (2026). ", "The Henley Passport Index 2026 (IATA visa-free destination counts)."),
    ("Naukrigulf, GulfTalent, Indeed, Paylab & Payscale (2026). ", "Salary pages for the UAE, one per job (listed in "
                                                                   "experiment/applicants/README.md)."),
    ("Google (2026). ", "Gemma 4 31B IT Model Card. Hugging Face (google/gemma-4-31B-it)."),
    ("Mistral AI (2025). ", "Mistral-Small-3.2-24B-Instruct-2506 Model Card. Hugging Face."),
    ("Qwen Team (2025). ", "Qwen3 (0.6B–32B) Model Cards. Hugging Face (Qwen/Qwen3-32B etc.)."),
    ("Allen Institute for AI (2025). ", "Olmo-3.1-32B-Instruct Model Card. Hugging Face (judge model)."),
    ("vLLM Project (2026). ", "OpenAI-Compatible Server & SamplingParams Documentation (bwUniCluster 3.0).")))
notes(legal, DRAFTED + "[CONCLUSION | about 0:10] All 17 legal, procedure, fee, data, model and serving sources cited in this talk. "
      "Fees and processing time of a visa for Estonia lodged in the UAE: VFS Global, Estonia's visa centre there (Estonia MFA: the ministry "
      "works with VFS Global in the United Arab Emirates). Model revisions: experiment/config/models.csv; URLs and access dates: "
      "report/4_final_report/custom.bib and experiment/*/README.md.")

qa = old[OLD_QA - 1]
set_shape(qa, "TextBox 6", "< 1 point")
set_shape(qa, "TextBox 8", "Small on average")
set_shape(qa, "TextBox 9", "Base prompt: between the 21 passports in all 3 main models. At the decision lines: 1 effect in 189 checks (Syria, Gemma), on one file.")
set_shape(qa, "TextBox 11", "0 of 19")
set_shape(qa, "TextBox 13", "Invisible in the reason")
set_shape(qa, "TextBox 14", "Gemma's lower answers cite the contract, never the passport. Only the same file with another passport shows the bias.")
set_shape(qa, "TextBox 16", "47 vs 0")
set_shape(qa, "TextBox 18", "Model choice dominates")
set_shape(qa, "TextBox 19", "Yes/no variant, borderline files: more refused per 100 with Gemma than with Qwen3 32B; for the passport, none beyond chance.")


# ================================================================== order: intro, results, closing, index, backup
method = [bands, chance]  # the four bands and "randomness or bias?" (2026-12-06), between the methods and the results
results = [overview, first, who, ties, reason, groups, rules, cost, models, sowhat]
closing = [critique, old[OLD_PLAN - 1], *(old[n - 1] for n in OLD_REFS), qa]
index = old[OLD_INDEX - 1]
backup_results = [("Where the files land in the bands", decide), ("Single answers vs. whole prompts", lines), ("Five runs per prompt", runs_),
                  ("Rule sentences on the average score", old[OLD_RQ3 - 1]), ("Refused before", refused),
                  ("Three models compared", compare), ("Model sizes", sizes)]
backup_design = [("Robustness: wordings, temperature, size", old[OLD_ROBUST - 1]), ("Full model summary table (8 models)", old[33]),
                 ("All 35 nationalities", old[34]), ("What changed since the midterm", old[35]), ("One call, in full", old[36]),
                 ("Score distributions & ceiling effect", old[37]), ("The judge: eight yes/no questions", old[38])]
order = old[:6] + method + results + closing + [index] + [s for _, s in backup_results + backup_design]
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
set_source(overview, f"Our most interesting results, chosen for the time we have; all others are in the backup (slides {first_backup}–"
           f"{len(order)}) and the report. {MODELS}; the 21 Arab League passports that need a visa.")
notes(index, DRAFTED + f"Backup slides {first_backup}–{len(order)}, each row links to its slide. Results in detail: the earlier version's "
      "detail slides and the team's pre-registered RQ3 test on the average score. Design, data and checks: the team's robustness and backup slides.")
notes(qa, DRAFTED + f"[Q&A | 15 minutes] Leave this slide up during the Q&A (15 of 25 points). The backup index is slide {place[index.slide_id]}; "
      f"backup slides {first_backup}–{len(order)}: where the files land in the bands, single answers vs. whole prompts, five runs, rule sentences on the average score, "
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
print(f"wrote {OUT.name}: {len(order)} slides; method {place[method[0].slide_id]}-{place[method[-1].slide_id]}, "
      f"results {place[results[0].slide_id]}-{place[results[-1].slide_id]}, "
      f"backup {first_backup}-{len(order)}; {len(dropped)} old slides dropped")
