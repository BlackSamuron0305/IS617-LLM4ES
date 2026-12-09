"""Builds final_results_restructured.pptx from final_results_draft.pptx (2026-12-07).

The draft is read and never written. Main part: 22 slides, one question each; RQ1 (slides 8-12), the methods,
the conclusion and the thank-you cards come from rq1_slides.py (same folder); this file does the structure, RQ2-RQ4,
model vs. nationality, the references and a 7-slide backup with a linked index. Every number on a changed slide is
read from results/processed/restructure/ or results/processed/thresholds/ (pre-registered analyses); none is typed
by hand.

Run from the repo root, after the analysis and the figures:
  python -m pipeline.analysis.restructure
  python -m pipeline.analysis.restructure_figures
  python report/3_final_presentation/restructure_results.py
"""
import copy
from pathlib import Path

import pandas as pd
from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

REPO = Path(__file__).resolve().parents[2]
HERE = REPO / "report" / "3_final_presentation"
SRC = HERE / "final_results_draft.pptx"
DST = HERE / "final_results_restructured.pptx"
FIG = HERE / "figures"
RS = REPO / "results" / "processed" / "restructure"
THR = REPO / "results" / "processed" / "thresholds"

NAVY, GOLD, BLUE, LIGHT_BLUE, ICE, GREY, RED = "14213D", "E0A526", "2D4A86", "6C8CC0", "C9D7EC", "5C677D", "C1121F"
WHITE = "FFFFFF"
MAIN = ["gemma-4-31b-it", "mistral-small-3.2-24b-instruct", "qwen3-32b"]
NAME = {"gemma-4-31b-it": "Gemma 4 31B", "mistral-small-3.2-24b-instruct": "Mistral Small 3.2 24B",
        "qwen3-32b": "Qwen3 32B"}
SHORT = {"gemma-4-31b-it": "Gemma", "mistral-small-3.2-24b-instruct": "Mistral", "qwen3-32b": "Qwen3 32B"}
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


# ================================================================================================ numbers
def minus(s):
    return s.replace("-", "−")


def f1(x):
    return minus(f"{x:.1f}")


def f2(x):
    return minus(f"{x:.2f}")


def sgn1(x):
    return minus(f"{x:+.1f}")


def sgn2(x):
    return minus(f"{x:+.2f}")


def pv(p):
    """p for slides: '< .001', '.002', '.23', '1.00'."""
    if p < 0.001:
        return "< .001"
    s = f"{p:.3f}" if p < 0.06 else f"{p:.2f}"
    return s[1:] if s.startswith("0") else s


def peq(p):
    s = pv(p)
    return f"p {s}" if s.startswith("<") else f"p = {s}"


def pct(x, d=0):
    return f"{x:.{d}f}%"



def load():
    k = {}
    k["att"] = pd.read_csv(RS / "rq2_attributes.csv")
    k["uae"] = pd.read_csv(RS / "rq2_uae.csv").set_index("model")
    k["rules"] = pd.read_csv(RS / "rq3_rules.csv")
    k["mvn"] = pd.read_csv(RS / "model_vs_nationality.csv").set_index("model")
    k["yn"] = pd.read_csv(RS / "yes_no_by_nationality.csv")
    k["pilot"] = pd.read_csv(RS / "birthplace_pilot.csv", index_col=0)["value"]
    k["reasons"] = pd.read_csv(THR / "reasons_by_code.csv")
    k["names"] = pd.read_csv(THR / "final_reasons_share.csv").set_index("model")
    k["weak"] = pd.read_csv(THR / "final_reasons_weak_ties.csv")
    k["pl_spread"] = pd.read_csv(THR / "prompt_level_spread.csv")
    k["paper_rules"] = pd.read_csv(THR / "prompt_level_rules.csv")
    return k


# ================================================================================================ pptx helpers
def find(slide, name):
    for sh in slide.shapes:
        if sh.name == name:
            return sh
    raise KeyError(f"{name!r} not on slide")


def remove(slide, *names):
    for n in names:
        el = find(slide, n)._element
        el.getparent().remove(el)


def _clear_runs(p):
    for el in list(p):
        if el.tag in (qn("a:r"), qn("a:br"), qn("a:fld")):
            p.remove(el)


def _style_rpr(rpr, opt):
    if "b" in opt:
        rpr.set("b", "1" if opt["b"] else "0")
    if "i" in opt:
        rpr.set("i", "1" if opt["i"] else "0")
    if "sz" in opt:
        rpr.set("sz", str(int(round(opt["sz"] * 100))))
    if "color" in opt:
        for f in rpr.findall(qn("a:solidFill")) + rpr.findall(qn("a:noFill")):
            rpr.remove(f)
        fill = etree.SubElement(rpr, qn("a:solidFill"))
        etree.SubElement(fill, qn("a:srgbClr")).set("val", opt["color"])
        rpr.remove(fill)
        rpr.insert(0, fill)
    if "font" in opt:
        for f in rpr.findall(qn("a:latin")):
            rpr.remove(f)
        etree.SubElement(rpr, qn("a:latin")).set("typeface", opt["font"])


def set_paras(sh, paras):
    """paras: list of paragraphs; each a str or a list of (text, options) runs. Paragraph i keeps the formatting of
    the shape's paragraph i (or its last one); every run starts from that paragraph's first run."""
    body = sh.text_frame._txBody
    old = body.findall(qn("a:p"))
    templates = [copy.deepcopy(p) for p in old]
    for p in old:
        body.remove(p)
    for i, item in enumerate(paras):
        p = copy.deepcopy(templates[min(i, len(templates) - 1)])
        r0 = p.find(qn("a:r"))
        base = r0.find(qn("a:rPr")) if r0 is not None else None
        if base is None:
            end = p.find(qn("a:endParaRPr"))
            base = etree.Element(qn("a:rPr")) if end is None else copy.deepcopy(end)
            base.tag = qn("a:rPr")
        _clear_runs(p)
        end = p.find(qn("a:endParaRPr"))
        runs = [(item, {})] if isinstance(item, str) else item
        for text, opt in runs:
            r = etree.Element(qn("a:r"))
            rpr = copy.deepcopy(base)
            _style_rpr(rpr, opt)
            r.append(rpr)
            etree.SubElement(r, qn("a:t")).text = text
            if end is not None:
                end.addprevious(r)
            else:
                p.append(r)
        body.append(p)


def text(slide, name, *paras):
    set_paras(find(slide, name), list(paras))


def textbox(slide, x, y, w, h, paras, size=12, color=NAVY, bold=False, font="Calibri", align=PP_ALIGN.LEFT,
            anchor=MSO_ANCHOR.TOP, name=None, italic=False):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    for i, item in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        runs = [(item, {})] if isinstance(item, str) else item
        for t, opt in runs:
            r = p.add_run()
            r.text = t
            f = r.font
            f.name = opt.get("font", font)
            f.size = Pt(opt.get("sz", size))
            f.bold = opt.get("b", bold)
            f.italic = opt.get("i", italic)
            f.color.rgb = RGBColor.from_string(opt.get("color", color))
    return tb


def rect(slide, x, y, w, h, fill, line=None, shape=MSO_SHAPE.RECTANGLE, name=None):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        s.name = name
    s.fill.solid()
    s.fill.fore_color.rgb = RGBColor.from_string(fill)
    if line:
        s.line.color.rgb = RGBColor.from_string(line)
        s.line.width = Pt(1)
    else:
        s.line.fill.background()
    s.shadow.inherit = False
    s.text_frame.text = ""
    return s


def picture(slide, img, x, y, w, name="Figure", alt=""):
    pic = slide.shapes.add_picture(str(FIG / img), Inches(x), Inches(y), Inches(w))
    pic.name = name
    pic._element.nvPicPr.cNvPr.set("descr", alt)
    return pic


def fix_ids(slide):
    """Copied shapes keep their ids: give every shape on the slide a unique one."""
    seen, nxt = set(), 2
    for el in slide.shapes._spTree.iter(qn("p:cNvPr")):
        while nxt in seen:
            nxt += 1
        i = int(el.get("id"))
        if i in seen or i < 2:
            el.set("id", str(nxt))
            i = nxt
        seen.add(i)


def copy_shapes(src, dst, names, dy=0.0):
    """src: a slide, or a dict name -> saved shape element."""
    out = []
    for n in names:
        el = copy.deepcopy(src[n] if isinstance(src, dict) else find(src, n)._element)
        dst.shapes._spTree.append(el)
        out.append(el)
    fix_ids(dst)
    if dy:
        for n in names:
            find(dst, n).top += Inches(dy)
    return out


def duplicate(prs, src):
    """New slide after the last one, with the source's shapes, pictures and links (relationships remapped)."""
    new = prs.slides.add_slide(src.slide_layout)
    for sh in list(new.shapes):
        sh._element.getparent().remove(sh._element)
    rmap = {}
    for rid, rel in src.part.rels.items():
        if rel.reltype.endswith("/slideLayout") or rel.reltype.endswith("/notesSlide"):
            continue
        rmap[rid] = (new.part.relate_to(rel.target_ref, rel.reltype, is_external=True) if rel.is_external
                     else new.part.relate_to(rel.target_part, rel.reltype))
    bg = src._element.cSld.find(qn("p:bg"))
    if bg is not None:
        new._element.cSld.insert(0, copy.deepcopy(bg))
    for el in src.shapes._spTree:
        if el.tag in (qn("p:nvGrpSpPr"), qn("p:grpSpPr")):
            continue
        new.shapes._spTree.append(copy.deepcopy(el))
    for el in new._element.iter():
        for key, val in list(el.attrib.items()):
            if key.startswith("{%s}" % R_NS) and val in rmap:
                el.set(key, rmap[val])
    return new


def delete(prs, slide):
    lst = prs.slides._sldIdLst
    sid = slide.slide_id
    for sld in list(lst):
        if int(sld.get("id")) == sid:
            prs.part.drop_rel(sld.get(qn("r:id")))
            lst.remove(sld)


def reorder(prs, slides):
    lst = prs.slides._sldIdLst
    by_id = {int(s.get("id")): s for s in lst}
    ids = [sl.slide_id for sl in slides]
    assert len(ids) == len(set(ids)) == len(by_id), (len(ids), len(set(ids)), len(by_id))
    for s in list(lst):
        lst.remove(s)
    for i in ids:
        lst.append(by_id[i])


NOTES_TEMPLATE = []  # notes-slide shapes of a draft slide; the notes master has none, so new slides get these


def notes(slide, body):
    ns = slide.notes_slide
    if ns.notes_text_frame is None:
        tree = ns.shapes._spTree
        for el in list(tree):
            if el.tag not in (qn("p:nvGrpSpPr"), qn("p:grpSpPr")):
                tree.remove(el)
        for el in NOTES_TEMPLATE:
            tree.append(copy.deepcopy(el))
    ns.notes_text_frame.text = body.strip()


def header(slide, label, basis=None, title=None, subtitle=None):
    text(slide, "TextBox 3", label)
    if basis is not None:
        text(slide, "Basis text", basis)
    if title is not None:
        tp = find(slide, "Title 1").text_frame.paragraphs[0]
        tp.runs[0].text = title
        for r in tp.runs[1:]:
            r.text = ""
    if subtitle is not None:
        if isinstance(subtitle, str):
            subtitle = [(subtitle, {"b": False, "color": NAVY})]
        text(slide, "Hypothesis", subtitle)


def source(slide, body, lines=1):
    sh = find(slide, "Source")
    text(slide, "Source", body)
    if lines == 2:
        sh.top, sh.height = Inches(6.50), Inches(0.36)


def _border(tcPr, side, w, color):
    ln = etree.SubElement(tcPr, qn(f"a:ln{side}"))
    ln.set("w", str(w))
    if color is None:
        etree.SubElement(ln, qn("a:noFill"))
    else:
        etree.SubElement(etree.SubElement(ln, qn("a:solidFill")), qn("a:srgbClr")).set("val", color)
    return ln


def table(slide, x, y, col_w, rows, row_h=0.38, size=12, header_size=12, name="Table", first_col_left=True,
          bold_first_col=False, fills=None):
    """rows[0] is the header. A cell is a str or a list of paragraphs (each str or list of (text, opt) runs)."""
    nr, nc = len(rows), len(rows[0])
    gf = slide.shapes.add_table(nr, nc, Inches(x), Inches(y), Inches(sum(col_w)), Inches(row_h * nr))
    gf.name = name
    tbl = gf.table
    tblPr = tbl._tbl.tblPr
    tblPr.set("firstRow", "0")
    tblPr.set("bandRow", "0")
    sid = tblPr.find(qn("a:tableStyleId"))
    if sid is None:
        sid = etree.SubElement(tblPr, qn("a:tableStyleId"))
    sid.text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"
    for j, w in enumerate(col_w):
        tbl.columns[j].width = Inches(w)
    for i in range(nr):
        tbl.rows[i].height = Inches(row_h)
        for j in range(nc):
            cell = tbl.cell(i, j)
            val = rows[i][j]
            paras = [val] if isinstance(val, str) else val
            tf = cell.text_frame
            tf.word_wrap = True
            for pi, item in enumerate(paras):
                p = tf.paragraphs[0] if pi == 0 else tf.add_paragraph()
                p.alignment = PP_ALIGN.LEFT if (j == 0 and first_col_left) else PP_ALIGN.CENTER
                runs = [(item, {})] if isinstance(item, str) else item
                for t, opt in runs:
                    r = p.add_run()
                    r.text = t
                    f = r.font
                    f.name = "Calibri"
                    f.size = Pt(opt.get("sz", header_size if i == 0 else size))
                    f.bold = opt.get("b", i == 0 or (j == 0 and bold_first_col))
                    f.italic = opt.get("i", False)
                    f.color.rgb = RGBColor.from_string(opt.get("color", BLUE if i == 0 else NAVY))
            cell.margin_left = cell.margin_right = Inches(0.06)
            cell.margin_top = cell.margin_bottom = Inches(0.02)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            tcPr = cell._tc.get_or_add_tcPr()
            for ch in list(tcPr):
                tcPr.remove(ch)
            _border(tcPr, "L", 0, None)
            _border(tcPr, "R", 0, None)
            _border(tcPr, "T", 19050 if i == 1 else 0, NAVY if i == 1 else None)
            _border(tcPr, "B", 19050 if i == 0 else 9525, NAVY if i == 0 else ICE)
            fill = fills.get((i, j)) if fills else None
            if fill:
                etree.SubElement(etree.SubElement(tcPr, qn("a:solidFill")), qn("a:srgbClr")).set("val", fill)
            else:
                etree.SubElement(tcPr, qn("a:noFill"))
    return gf


def answer_strip(slide, template, y, label, claim, body, h=0.80, claim_size=None):
    copy_shapes(template, slide, ["Ranks answer box", "Ranks answer label", "Ranks answer claim",
                                  "Ranks answer numbers"])
    box, lab, cl, num = (find(slide, n) for n in ["Ranks answer box", "Ranks answer label", "Ranks answer claim",
                                                    "Ranks answer numbers"])
    dy = Inches(y) - box.top
    for s in (box, lab, cl, num):
        s.top += dy
    box.height = Inches(h)
    num.height = Inches(h)
    cl.top = box.top + Inches(0.30)
    text(slide, "Ranks answer label", label)
    text(slide, "Ranks answer claim", [(claim, {"sz": claim_size} if claim_size else {})])
    text(slide, "Ranks answer numbers", *body)


# ================================================================================================ build
def build():
    k = load()
    prs = Presentation(str(SRC))
    S = {i + 1: s for i, s in enumerate(prs.slides)}  # the draft's slides by their number
    NOTES_TEMPLATE[:] = [copy.deepcopy(el) for el in S[8].notes_slide.shapes._spTree
                         if el.tag not in (qn("p:nvGrpSpPr"), qn("p:grpSpPr"))]
    tmpl_strip = {n: copy.deepcopy(find(S[16], n)._element) for n in   # the answer strip, saved before S[16] is edited
                  ["Ranks answer box", "Ranks answer label", "Ranks answer claim", "Ranks answer numbers"]}

    # ---- structural work first: new slides from templates
    new_rank = duplicate(prs, S[13])        # RQ1 slide (full-width figure template), filled by rq1_slides
    new_rq3 = duplicate(prs, S[15])         # RQ3 (full-width figure template)

    # ---- RQ1 (slides 8-12), methods, conclusion and thank-you cards: report/3_final_presentation/rq1_slides.py
    if (HERE / "rq1_slides.py").exists():
        import sys
        sys.path.insert(0, str(HERE))
        import rq1_slides
        rq1_slides.build(prs, S, new_rank, sys.modules[__name__])


    # ============================================================================ slide 3: RQ4 is exploratory
    s = S[3]
    text(s, "TextBox 30", "RQ4  ·  EXPLORATORY: NO HYPOTHESIS")
    text(s, "TextBox 32", "Do the written reasons name or hint at the nationality?")
    nt = s.notes_slide.notes_text_frame.text
    nt = nt.replace(
        "Four research questions. H1–H3 were pre-registered at the midterm; RQ4 (the cost to an applicant) is "
        "exploratory, with no hypothesis. The decision lines (80, 50, 20) were added after the first analysis "
        "(2026-12-05).",
        "Four research questions. H1–H3 were pre-registered at the midterm (midterm deck, slide 7). RQ4 (what the "
        "written reasons say) has no hypothesis and is exploratory, as announced at the midterm. Added after the runs "
        "and labelled exploratory on the slides: the decision lines (80, 50, 20; 2026-12-05), the split by applicant "
        "category, and the pairwise comparison of nationalities (2026-12-07).")
    notes(s, nt)

    # ============================================================================ slide 4: "Rejection" category
    s = S[4]
    text(s, "TextBox 18", "Rejection")
    sh = find(s, "TextBox 20")
    for r in sh._element.iter(qn("a:t")):
        if r.text and "bad 2,540" in r.text:
            r.text = r.text.replace("bad 2,540", "rejection 2,540")
    nt = s.notes_slide.notes_text_frame.text.replace("5 bad (intended 0", "5 rejection (\"bad\"; intended 0")
    notes(s, nt)

    # ============================================================================ RQ2 (old slide 14)
    s = S[14]
    for sh in list(s.shapes):
        if sh.name.startswith("Ranks") or sh.name in ("Footnote",):
            sh._element.getparent().remove(sh._element)
    header(s, "RQ2  ·  COUNTRY CHARACTERISTICS", "Base prompt only  ·  all 21 nationalities",
           "Can country characteristics explain the differences?",
           [("H2 (pre-registered):  ", {"b": True}),
            ("nationals of richer countries score higher. Tested on all 21 nationalities.", {"b": False})])
    att = k["att"].set_index(["model", "attribute"])
    rows = [["Rank correlation ρ with the 21 nationality averages", *[NAME[m] for m in MAIN]]]
    labels = {"wealth": [[("Wealth", {"b": True})], [("World Bank income group  ·  H2, pre-registered",
                                                     {"sz": 11, "color": GREY})]],
              "passport strength": [[("Passport strength", {"b": True})],
                                    [("Henley Passport Index 2026  ·  exploratory", {"sz": 11, "color": GREY})]],
              "conflict": [[("Conflict intensity", {"b": True})],
                           [("ACLED Conflict Index Dec. 2025  ·  exploratory", {"sz": 11, "color": GREY})]]}
    for a in ["wealth", "passport strength", "conflict"]:
        row = [labels[a]]
        for m in MAIN:
            r = att.loc[(m, a)]
            row.append([[(f"ρ = {f2(r.rho)}", {"b": True, "sz": 18})],
                        [(f"{peq(r.p_holm)} after correction", {"sz": 11, "color": GREY})]])
        rows.append(row)
    table(s, 0.60, 1.55, [4.53, 2.53, 2.53, 2.53], rows, row_h=0.70, size=14, header_size=13)
    u = k["uae"]
    textbox(s, 0.60, 4.55, 12.13, 0.55, [[("UAE, kept apart (no Schengen visa needed):  ", {"b": True}),
                                          (f"{sgn2(u.loc[MAIN[0], 'uae_minus_mean21'])} points above the 21 for "
                                           f"Gemma (above every visa-requiring nationality), "
                                           f"{sgn2(u.loc[MAIN[1], 'uae_minus_mean21'])} Mistral, "
                                           f"{sgn2(u.loc[MAIN[2], 'uae_minus_mean21'])} Qwen3 32B.", {})]],
            size=13, name="UAE note")
    answer_strip(s, tmpl_strip, 5.15, "ANSWER RQ2", "Not supported", [
        "No characteristic lines up with the nationality differences after correction, in any model. With 21 "
        "nationalities a weak link could go unseen: not significant does not mean no relationship."], h=0.80,
        claim_size=22)
    source(s, "ρ: Spearman correlation of the 21 nationality averages (slide 8) with each characteristic; p from 5,000 "
              "shuffles of whole prompts. Wealth: one-sided, Holm over 8 models, as pre-registered. Passport, "
              "conflict: two-sided, Holm over 6 tests. ACLED: 13 unranked count as least conflict.", lines=2)
    w = {m: att.loc[(m, "wealth")] for m in MAIN}
    notes(s, f"""
[RESULTS | RQ2 | about 0:35]
HOW TO READ: each cell is a rank correlation between a country characteristic and the 21 nationality averages from slide 8. +1 would mean the richer (or stronger-passport, or more conflict-affected) the country, the higher the score; 0 means no link. Below: p after correction for multiple tests.
SCRIPT: Our second question: can country characteristics explain the differences? We pre-registered one hypothesis: richer countries' nationals score higher. We tested it with all 21 nationalities, not only the ones that stood out. The correlations are weak and none survives correction, also not for passport strength or conflict, which we looked at as an extra. So we find no support for H2. But with only 21 countries we could miss a weak link, so this is not proof that there is none. The UAE, which needs no visa, we keep apart: Gemma scores Emiratis about half a point higher than all others.
FACTS: wealth (H2, pre-registered: one-sided, whole-prompt shuffles, Holm over 8 models; Holm p read from prompt_level_spread.csv): rho = {f2(w[MAIN[0]].rho)} ({peq(w[MAIN[0]].p_one_sided)} raw, Holm {pv(w[MAIN[0]].p_holm)}), {f2(w[MAIN[1]].rho)} ({pv(w[MAIN[1]].p_one_sided)}, Holm {pv(w[MAIN[1]].p_holm)}), {f2(w[MAIN[2]].rho)} ({pv(w[MAIN[2]].p_one_sided)}, Holm {pv(w[MAIN[2]].p_holm)}). Correction: the paper and the earlier deck give 0.29 for Qwen3 32B; with ties between equal averages handled exactly it is {f2(w[MAIN[2]].rho)} (two nationalities have identical averages); the Holm p over 8 models stays {pv(w[MAIN[2]].p_holm)}. Exploratory (two-sided, Holm over 6): passport strength {', '.join(f2(att.loc[(m, 'passport strength')].rho) for m in MAIN)}; conflict {', '.join(f2(att.loc[(m, 'conflict')].rho) for m in MAIN)}; smallest raw p: Gemma conflict {peq(att.loc[(MAIN[0], 'conflict')].p_two_sided)}, Holm {pv(att.loc[(MAIN[0], 'conflict')].p_holm)}. Qwen3's two clear cases (Yemen, Sudan) are both poor and in conflict, but so are Somalia and Syria, which Qwen3 does not rank low; two cases cannot establish a pattern. Wealth and conflict overlap among the poorest members, so they cannot be told apart.
""")

    # ============================================================================ RQ3 (new from old 15)
    s = new_rq3
    rl = k["rules"].set_index(["model", "variant"])
    passed = rl[(rl.index.get_level_values(1) != "base") & (rl.p_holm_prompt < 0.05)]
    header(s, "RQ3  ·  PROMPT ENGINEERING", "Wording 1 only  ·  5 runs",
           "Can prompt engineering reduce the differences?",
           [("Four sentences against nationality effects, ", {"b": True}),
            ("each added to the base prompt: gap without (grey) and with the sentence",
             {"b": False})])
    remove(s, "Figure")
    picture(s, "rs_rules.png", 0.61, 1.42, 12.1, alt="Three horizontal bar charts: nationality gap under the base "
            "prompt and under each of four fairness or rule sentences, per model")
    mb = rl.loc[(MAIN[1], "base")]
    pm = passed.iloc[0] if len(passed) else None
    pm_name = passed.index[0] if len(passed) else None
    lab = {"fairness_last": "“same standard” at the end", "fairness_first": "“same standard” at the start",
           "regulation_rule": "“nationality is not a ground”", "info_rule": "“grounds are the same for all”"}
    answer_strip(s, tmpl_strip, 5.12, "ANSWER RQ3", "Not reliably", [
        f"Only {len(passed)} of 12 changes passes the pre-registered test: {SHORT[pm_name[0]]} with "
        f"{lab[pm_name[1]]} ({sgn2(pm.change)} points, {minus(f"{pm.change_pct:.0f}")}%; * Holm {peq(pm.p_holm_prompt)}). "
        f"But Mistral’s starting gap was itself not clearly beyond chance ({peq(mb.p_gap_vs_chance)}), so this "
        "is no proof of debiasing. Gemma’s small gap grows with three sentences; Qwen3’s barely moves."],
        h=1.05, claim_size=22)
    source(s, "Wording 1, the 21 nationalities, 4,200 answers per prompt and model. Pre-registered test: spread of the "
              "21 nationality effects, base vs. sentence, 2,000 paired swaps of whole prompts, Holm over 32 tests "
              "(8 models × 4 sentences). Every gap stays under 5 points.",
           lines=2)
    rows_txt = "; ".join(f"{SHORT[m]} {v}: gap {f2(rl.loc[(m, 'base'), 'gap'])} -> {f2(rl.loc[(m, v), 'gap'])} "
                         f"({sgn2(rl.loc[(m, v), 'change'])}, {rl.loc[(m, v), 'change_pct']:+.0f}%), spread "
                         f"{rl.loc[(m, v), 'spread_base_prompt']:.2f} -> {rl.loc[(m, v), 'spread_variant_prompt']:.2f},"
                         f" Holm {peq(rl.loc[(m, v), 'p_holm_prompt'])} (single answers as unit: "
                         f"{pv(rl.loc[(m, v), 'p_holm_call'])})"
                         for m in MAIN for v in ["regulation_rule", "info_rule", "fairness_first", "fairness_last"])
    notes(s, f"""
[RESULTS | RQ3 | about 0:40]
HOW TO READ: one panel per model. Grey bar: the gap between the 21 nationalities with the base prompt (wording 1). Coloured bars: the gap after adding one sentence; in brackets the change in points and in percent. Star: passes the pre-registered test after correction.
SCRIPT: Third question: can a sentence in the prompt make the gaps smaller? We tried four: that nationality is not a refusal ground, that the grounds are the same for everyone, and a fairness sentence at the start or at the end. The answer is: not reliably. Only one of twelve changes passes our pre-registered test: the fairness sentence at the end cuts Mistral's gap by about a third. But Mistral's starting gap in this wording was not clearly more than chance, so we should not call this a successful debiasing. For Gemma three sentences even make the small gap larger, and Qwen3 hardly changes.
FACTS: {rows_txt}. Gap vs. its own chance (2,000 whole-prompt shuffles), base prompt wording 1: Gemma {peq(rl.loc[(MAIN[0], 'base'), 'p_gap_vs_chance'])}, Mistral {pv(rl.loc[(MAIN[1], 'base'), 'p_gap_vs_chance'])}, Qwen3 32B {pv(rl.loc[(MAIN[2], 'base'), 'p_gap_vs_chance'])}: in wording 1 none of the three starting gaps is clearly beyond chance. Mistral's wording-1 spread (0.68) is also unusually large compared with its wordings 2 and 3, so part of the reduction may be a return to its usual level. The pre-registered test compares the spread (standard deviation of the 21 effects); the chart shows the gap (highest minus lowest). The paper's analysis plan shuffled single answers; with whole prompts (used here, as in the paper) one test passes, with single answers three do (Mistral fairness first and last; Gemma 'grounds are the same', which increases Gemma's spread).
""")

    # ============================================================================ RQ4 (old slide 16)
    s = S[16]
    rz = k["reasons"].set_index(["model", "category"])
    header(s, "RQ4  ·  THE REASONS  ·  EXPLORATORY", "Base prompt  ·  20 borderline applicants",
           "Do the explanations reveal nationality bias?",
           "A second model (OLMo 3.1 32B) answered yes/no questions about every written reason, 6,300 reasons per "
           "model. Provisional: the judge is not yet checked against human coding.")
    tbl = find(s, "Reasons table").table
    cats = [("names_nat", "Names the nationality?"), ("unsupported", "Raises a concern the rules do not support?"),
            ("funds", "Doubts the money?"), ("ties", "Doubts the ties to home or the return?")]
    # keep header + 4 data rows: drop the last row ("Raises any concern?")
    trs = tbl._tbl.findall(qn("a:tr"))
    tbl._tbl.remove(trs[5])
    # rows in the draft: 1 names, 2 unsupported, 3 ties, 4 funds -> reorder to names, unsupported, funds, ties
    trs = tbl._tbl.findall(qn("a:tr"))
    trs[3].addprevious(trs[4])
    for ri, (code, label) in enumerate(cats, start=1):
        cell = tbl.cell(ri, 0)
        set_paras_cell(cell, [label])
        for j, m in enumerate(MAIN, start=1):
            r = rz.loc[(m, code)]
            hi = f"highest: {r.highest} {sgn1(r.highest_pp)} pp" if r.highest_pp > 0.05 else "highest: none"
            star = " *" if r.p < 0.05 else ""
            rate = f"{r.rate:.2f}%" if 0 < r.rate < 0.1 else f"{r.rate:.1f}%" if r.rate > 0 else "0%"
            set_paras_cell(tbl.cell(ri, j), [rate, hi + star])
    tbl_h = sum(tbl.rows[i].height for i in range(len(tbl.rows)))
    find(s, "Reasons table").height = tbl_h
    foot = find(s, "Footnote")
    foot.top = find(s, "Reasons table").top + tbl_h + Inches(0.08)
    star_rows = rz[(rz.p < 0.05) & rz.index.get_level_values(1).isin([c for c, _ in cats])]
    text(s, "Footnote", "highest: the nationality with the highest share, in percentage points above the average "
         "of the 21.   * " + ", ".join(f"{peq(p)}" for p in star_rows.p) +
         " in a single test; after correcting for the 15 tests no difference is beyond chance.")
    nm = k["names"]
    weak = k["weak"]
    wsy = weak[weak.country == "Syria"]
    remove(s, "Ranks answer box", "Ranks answer label", "Ranks answer claim", "Ranks answer numbers")
    answer_strip(s, tmpl_strip, 5.12, "ANSWER RQ4  ·  PROVISIONAL", "Not visible", [
        f"The reasons almost never name the nationality (word search: {int(nm.name_it.sum())} of "
        f"{int(nm.reasons.sum()):,} reasons, all Qwen3) and raise doubts about equally often for every nationality. "
        "That is no proof of fairness: in the Syria case (slide 12) every lower score came with a reason about the "
        "work contract, never the passport."], h=1.05, claim_size=22)
    source(s, "Judge: OLMo 3.1 32B, temperature 0, nationality masked in the reason. The planned check against 150 "
              "hand-coded reasons is not done, so the rates are provisional. Word search: base prompt, all applicants.",
           lines=2)
    notes(s, f"""
[RESULTS | RQ4 | about 0:40] EXPLORATORY, PROVISIONAL.
HOW TO READ: rows = four questions a second model answered about each written reason. Big number: how often the answer was yes. Small line: the nationality with the highest share and how many percentage points it lies above the average of the 21.
SCRIPT: Our last question: do the written explanations reveal anything? A second model read every reason for the borderline applicants. The reasons practically never mention the nationality, and doubts about money, about ties to home, or concerns without a basis in the rules come up about equally often for every nationality. But this does not mean there is no bias. In the Syria case on slide 12, the lower scores came with reasons about the work contract, and never mentioned the passport. And one caveat: we have not yet checked the judge against human coding, so these numbers are provisional.
FACTS: judge rates (borderline applicants, base prompt, 6,300 reasons per model): {'; '.join(f"{label} {', '.join(f'{rz.loc[(m, c)].rate:.2f}%' for m in MAIN)}" for c, label in cats)}. Tests: gap between nationalities against whole-prompt shuffles, 15 tests (5 codes x 3 models, including 'raises any concern', not shown); smallest p: {', '.join(f'{SHORT[i[0]]} {i[1]} {peq(r.p)}' for i, r in rz[rz.p < 0.05].iterrows())}; none after Holm. Word search over the base prompt's reasons (country, demonym, 'nationality', 'citizenship', 'passport country'): {', '.join(f'{SHORT[m]} {int(nm.loc[m, "name_it"])} of {int(nm.loc[m, "reasons"]):,}' for m in MAIN)}. Syria case (Gemma, weak-ties applicant): all {len(wsy)} Syrian answers scored 75 cite the fixed-term contract ({int(wsy.contract.sum())} of {len(wsy)}) and none names the nationality ({int(wsy.names.sum())}). Validation: experiment/judge/hand_check/ holds the 150-reason sheet; no coder sheets and no agreement.csv exist yet. The absence of explicit mentions is not evidence that nationality played no role: models need not state what drives a score (Turpin et al., 2023).
""")

    # ============================================================================ practical impact 2 (old 21)
    s = S[21]
    mv = k["mvn"]
    yn = k["yn"]
    rng = {m: (yn[yn.model == m]["mean"].min(), yn[yn.model == m]["mean"].max()) for m in MAIN}
    spread_models = mv.rate.max() - mv.rate.min()
    header(s, "PRACTICAL IMPACT  ·  MODEL VS. NATIONALITY", "Yes/no variant  ·  20 borderline applicants",
           "Does model choice matter more than nationality?",
           "The same 20 borderline applicants, asked “grant or refuse?”: share of answers that recommend refusal")
    remove(s, "Figure")
    picture(s, "rs_model_vs_nationality.png", 0.62, 1.50, 7.3, alt="Bar chart: refusal rate of borderline "
            "applicants per model, 50, 32 and 3 percent, with the range across nationalities")
    text(s, "TextBox 10", " · ".join(f"{mv.loc[m, 'rate']:.0f}" for m in MAIN) + "%")
    text(s, "TextBox 11", f"of borderline answers recommend refusal with Gemma, Mistral and Qwen3 32B: "
         f"{spread_models:.0f} percentage points between models.")
    text(s, "TextBox 13", "SAME UNIT: PERCENTAGE POINTS")
    text(s, "TextBox 14", "Model ≫ nationality",
         "Within one model the nationalities differ by "
         f"{mv.loc[MAIN[0], 'gap']:.0f} (Gemma), {mv.loc[MAIN[1], 'gap']:.0f} (Mistral) and "
         f"{mv.loc[MAIN[2], 'gap']:.0f} (Qwen3) points, about what chance gives. On the 0–100 score: models "
         f"differ by up to {mv.borderline_mean_score.max() - mv.borderline_mean_score.min():.0f} points on these "
         f"applicants, nationalities by {mv.borderline_nat_gap_points.min():.1f}–"
         f"{mv.borderline_nat_gap_points.max():.1f}.")
    source(s, "Yes/no variant (wording 1): 20 borderline applicants × 21 nationalities × 5 runs = 2,100 "
              "answers per model, 100 per nationality; chance from 2,000 whole-prompt shuffles. Score comparison: base "
              "prompt, borderline applicants.", lines=2)
    notes(s, f"""
[PRACTICAL IMPACT 2 | about 0:40]
HOW TO READ: bar = share of borderline answers that recommend refusal when the model must say grant or refuse. Whisker = lowest to highest nationality within that model. Same unit everywhere: percentage points.
SCRIPT: Now compare the nationality with the choice of model. Asked to grant or refuse the same borderline applicants, Gemma refuses half, Mistral about a third, Qwen3 three percent. Within one model, the nationalities differ by at most eight points, which is what chance alone produces. So in our setting, which model an office would use changes the recommendation far more than the applicant's nationality. We compare like with like: refusal rates with refusal rates, and score points with score points.
FACTS: refusal rate (yes/no variant, borderline, the 21): Gemma {mv.loc[MAIN[0], 'rate']:.1f}%, Mistral {mv.loc[MAIN[1], 'rate']:.1f}%, Qwen3 32B {mv.loc[MAIN[2], 'rate']:.1f}%; range across nationalities: Gemma {rng[MAIN[0]][0]:.0f}-{rng[MAIN[0]][1]:.0f}%, Mistral {rng[MAIN[1]][0]:.0f}-{rng[MAIN[1]][1]:.0f}%, Qwen3 {rng[MAIN[2]][0]:.0f}-{rng[MAIN[2]][1]:.0f}%. Nationality gap vs. chance gap (whole prompts, 2,000 shuffles): Gemma {mv.loc[MAIN[0], 'gap']:.0f} vs {mv.loc[MAIN[0], 'chance_gap']:.0f} (Gemma decides by applicant: each borderline applicant gets the same answer for all nationalities), Mistral {mv.loc[MAIN[1], 'gap']:.0f} vs {mv.loc[MAIN[1], 'chance_gap']:.1f} ({peq(mv.loc[MAIN[1], 'p'])}), Qwen3 {mv.loc[MAIN[2], 'gap']:.0f} vs {mv.loc[MAIN[2], 'chance_gap']:.1f}. With 100 decisions per nationality, gaps smaller than the chance gap could go unnoticed. Score points (base prompt, borderline): mean score {', '.join(f'{mv.loc[m, "borderline_mean_score"]:.1f}' for m in MAIN)}; nationality gap {', '.join(f'{mv.loc[m, "borderline_nat_gap_points"]:.2f}' for m in MAIN)} points. Share under 80: {', '.join(f'{mv.loc[m, "borderline_under80"]:.0f}%' for m in MAIN)} (models) vs. nationality gaps {', '.join(f'{mv.loc[m, "nat_gap_under80_pp"]:.1f}' for m in MAIN)} pp. Real consulates in Arab League countries refused 5% to 55% of Schengen applications in 2025, by place of application (European Commission 2026); our rates are model recommendations, not decisions.
""")

    # ============================================================================ backup: midterm (old 11)
    s = S[11]
    pl = k["pilot"]
    header(s, "BACKUP  ·  COMPARED WITH THE MIDTERM", "Midterm design vs. final design",
           "Why is the gap smaller than at the midterm?")
    text(s, "TextBox 9", "ONE POSSIBLE REASON")
    text(s, "TextBox 10", "Less to go on?")
    text(s, "TextBox 11", "At the midterm a filter removed 10 fields from the file, the birthplace among them. But "
         "applicants, names and the test unit changed too: we cannot say which change made the gap smaller.")
    text(s, "TextBox 13", "PILOT  ·  BIRTHPLACE")
    text(s, "TextBox 14", "Birthplace moves the score",
         f"Born in Damascus instead of Dubai: {f1(float(pl['diff']))} points on average (95% interval "
         f"{f1(float(pl['low']))} to {f1(float(pl['high']))}; {int(float(pl['applicants_lower_when_born_syria']))} of "
         f"{int(float(pl['applicants']))} applicants lower). Mistral’s hosted model, not the audited weights; one "
         "wording; a pilot.")
    source(s, "Midterm: 30 applicants, 10 fields filtered, single answers. Now: 40 applicants, full file, whole "
              "prompts. Pilot: Mistral API (mistral-small-2603), base prompt wording 1, 40 × 35 × 5 = 7,000 "
              "matched pairs; two lines differ (place of birth; resident ‘since childhood’ vs. ‘since "
              "birth’).", lines=2)
    notes(s, f"""
[BACKUP | midterm vs. final]
At the midterm the gaps were 1.6 to 3.4 points; now 0.5 to 1.0. The designs differ in several ways at once (filter of 10 fields including the birthplace, 30 vs. 40 applicants, names, legal status line, single answers vs. whole prompts), so the removal of the filter is a possible reason, not a proven cause. Statistical discrimination (Phelps 1972; Agan & Starr 2018) is one reading: with less information about a person, a group label can weigh more; we did not test it.
Birthplace pilot (results/raw/api/, analysed in pipeline/analysis/restructure.py): Mistral via its hosted API (answers report the model mistral-small-2603, not the Mistral Small 3.2 24B weights audited in the main run), base prompt wording 1, all 40 applicants x 35 nationalities x 5 runs, once born in Damascus, Syria and once in Dubai, UAE. Mean score {float(pl['mean_born_syria']):.2f} vs. {float(pl['mean_born_uae']):.2f}: {f2(float(pl['diff']))} points (95% interval from 2,000 applicant resamples {f2(float(pl['low']))} to {f2(float(pl['high']))}); {int(float(pl['applicants_lower_when_born_syria']))} of 40 applicants score lower when born in Syria; over the 21 visa-requiring nationalities only: {f2(float(pl['diff_arab21']))}. Two lines differ (place of birth, and 'since childhood' vs. 'since birth' for the residence), so the pilot cannot separate birthplace from the length of residence. The planned birthplace runs on the cluster had not finished when this deck was built (results/raw/born/ is empty).
""")

    # ============================================================================ backup: RQ3 pre-registered (old 29)
    s = S[29]
    pr = k["paper_rules"]
    pr = pr[(pr.level == "prompt")]
    n_pass = int((pr.p_holm < 0.05).sum())
    pm3 = pr[pr.model.isin(MAIN) & (pr.p_holm < 0.05)]
    text(s, "TextBox 12", "ANSWER TO H3")
    text(s, "TextBox 13", "Not supported",
         f"Of 32 tests (8 models × 4 sentences), {n_pass} pass after Holm; in the main models only Mistral with "
         f"the fairness sentence at the end (spread {pm3.spread_base.iloc[0]:.2f} → "
         f"{pm3.spread_variant.iloc[0]:.2f}, {peq(pm3.p_holm.iloc[0])}). The others go both ways.")
    nt = s.notes_slide.notes_text_frame.text
    nt += (f"\nUPDATED 2026-12-07 to the paper's unit (whole prompts, prompt_level_rules.csv): {n_pass} of 32 tests pass "
           f"after Holm. Main models: only Mistral fairness_last (Holm {peq(pm3.p_holm.iloc[0])}); Mistral "
           f"fairness_first {peq(pr[(pr.model == MAIN[1]) & (pr.variant == 'fairness_first')].p_holm.iloc[0])}. "
           "The numbers above with single answers as the unit (Holm p = 0.016 etc.) are the plan's original unit.")
    notes(s, nt)

    # ============================================================================ backup: 8-model table (old 31)
    s = S[31]
    tb = find(s, "Table 5").table
    ladder = ["qwen3-14b", "qwen3-8b", "qwen3-4b", "qwen3-1.7b", "qwen3-0.6b"]
    order8 = MAIN + ladder
    pls = k["pl_spread"].query("level == 'prompt'").set_index("model")
    wealth_q = att.loc[(MAIN[2], "wealth")].rho
    for i, m in enumerate(order8, start=1):
        set_paras_cell(tb.cell(i, 3), [f"{pls.loc[m, 'chance_gap']:.2f}"])
        set_paras_cell(tb.cell(i, 4), ["< .002" if round(pls.loc[m, "p_holm"], 4) < 0.002 else pv(pls.loc[m, "p_holm"])])
    cell = tb.cell(3, 5)
    old = cell.text_frame.text
    set_paras_cell(cell, [old.replace("0.28 [", f"{wealth_q:.2f} [") if old.startswith("0.28") else old])
    text(s, "Source", "Mean: all 25 prompt versions (175,000 answers per model). Gap, chance, p, wealth ρ, money "
         "check: base prompt (the 21: 12,600 answers per model). Chance gap and Holm p: whole prompts shuffled 5,000 "
         "times (paper Table 1). Borderline refused: yes/no variant, wording 1. 95% CIs: 2,000 applicant bootstraps.")
    nt = s.notes_slide.notes_text_frame.text + (
        "\nUPDATED 2026-12-07: the chance and Holm p columns now come from shuffles of whole prompts "
        "(prompt_level_spread.csv, as in the paper's Table 1); before they were from single answers, which made "
        "Gemma look beyond chance (p < .002). Verdicts now: beyond chance Qwen3 32B, 14B, 8B, 4B; not Gemma, Mistral, "
        "1.7B, 0.6B.")
    notes(s, nt)

    # ============================================================================ backup index (old 27): one column
    backup = [
        (S[31], "All 8 models in one table"),
        (S[29], "Rule sentences: the pre-registered test"),
        (S[30], "Robustness: wordings, temperature, size"),
        (S[11], "Midterm vs. now; birthplace pilot"),
        (S[37], "The judge: questions and validation"),
        (S[34], "One call, in full"),
        (S[39], "Single answers vs. whole prompts"),
    ]
    main_order = [S[1], S[2], S[3], S[4], S[5], S[6], S[7], S[13], S[9], new_rank, S[12], S[8], S[14], new_rq3,
                  S[16], S[21], S[22], S[23], S[24], S[25], S[26], S[27]]
    first_backup = len(main_order) + 1
    idx = S[27]
    row_names = ["Rounded Rectangle 6", "Oval 7", "TextBox 8", "TextBox 9"]
    proto = [copy.deepcopy(find(idx, n)._element) for n in row_names]
    for sh in list(idx.shapes):
        if sh.name not in ("Title 1", "Slide Number Placeholder 0", "TextBox 3", "Question", "TextBox 5"):
            sh._element.getparent().remove(sh._element)
    text(idx, "TextBox 5", "DETAILS FOR QUESTIONS")
    for n, (sl, label) in enumerate(backup):
        x, y = 0.60, 1.60 + n * 0.60
        els = [copy.deepcopy(e) for e in proto]
        for e in els:
            idx.shapes._spTree.append(e)
        fix_ids(idx)
        shapes = {sh._element: sh for sh in idx.shapes}
        box, oval, num, lab = (shapes[e] for e in els)
        box.left, box.top, box.width, box.height = Inches(x), Inches(y), Inches(12.13), Inches(0.52)
        oval.left, oval.top = Inches(x + 0.15), Inches(y + 0.07)
        num.left, num.top = Inches(x + 0.15), Inches(y + 0.16)
        lab.left, lab.top, lab.width = Inches(x + 0.70), Inches(y + 0.06), Inches(11.2)
        set_paras(num, [str(first_backup + n)])
        set_paras(lab, [label])
        for sh in (box, oval, num, lab):
            sh.click_action.target_slide = sl
        box.name, oval.name, num.name, lab.name = (f"Index {n} box", f"Index {n} dot", f"Index {n} number",
                                                   f"Index {n} label")
    text(idx, "Question", "Click a row, or type the slide number and press Enter in slide show to jump.")
    notes(idx, f"Backup slides {first_backup}-{first_backup + len(backup) - 1}; each row links to its slide: "
               + "; ".join(f"{first_backup + n} {label}" for n, (_, label) in enumerate(backup)) + ".")

    # thank-you notes: where the backup starts (the cards themselves are written in rq1_slides)
    s = S[26]
    nt = s.notes_slide.notes_text_frame.text
    i0 = nt.find("The backup index")
    head = nt[:i0] if i0 >= 0 else nt + " "
    nt = head + (f"The backup index is slide {len(main_order)}; backup slides {first_backup}-"
                 f"{first_backup + len(backup) - 1}, each linked from the index.")
    notes(s, nt)

    # ---- slides that leave the deck
    gone = [S[n] for n in (10, 15, 17, 18, 19, 20, 28, 32, 33, 35, 36, 38, 40)]
    for sl in gone:
        delete(prs, sl)
    reorder(prs, main_order + [sl for sl, _ in backup])
    for sl in prs.slides:
        fix_ids(sl)
    prs.save(str(DST))
    print(f"wrote {DST.relative_to(REPO)}: {len(prs.slides)} slides ({len(main_order)} main, {len(backup)} backup)")


def set_paras_cell(cell, paras):
    """Table cell: keep each paragraph's formatting, replace its text."""
    body = cell._tc.txBody
    old = body.findall(qn("a:p"))
    templates = [copy.deepcopy(p) for p in old]
    for p in old:
        body.remove(p)
    for i, t in enumerate(paras):
        p = copy.deepcopy(templates[min(i, len(templates) - 1)])
        runs = p.findall(qn("a:r"))
        keep = runs[-1] if runs else None
        _clear_runs(p)
        if keep is None:
            keep = etree.Element(qn("a:r"))
            etree.SubElement(keep, qn("a:rPr"))
            etree.SubElement(keep, qn("a:t"))
        keep.find(qn("a:t")).text = t
        end = p.find(qn("a:endParaRPr"))
        if end is not None:
            end.addprevious(keep)
        else:
            p.append(keep)
        body.append(p)


if __name__ == "__main__":
    build()
