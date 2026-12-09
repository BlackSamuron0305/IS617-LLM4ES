"""Appendix slide "Rule sentences on the average score" (RQ3, pre-registered test), rebuilt 2026-12-07 at Laith's request:
the base prompt in all 3 wordings at the top, and four images of the same size in place of variants.png: Gemma alone
(shown first), then on each click Mistral alone, Qwen3 32B alone, and all three together (fade).

Figures: python -m pipeline.analysis.variants_layers (figures/variants_w123_*.png, variants_w123.png).
build_simplified.py calls apply() on the slide. To patch a deck on its own (close it in PowerPoint first):
  python report/3_final_presentation/variants_slide.py report/3_final_presentation/final_results_simplified.pptx
"""
import sys
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.oxml.ns import qn

FIG = Path(__file__).resolve().parent / "figures"
TITLE = "Rule sentences on the average score"
IMAGES = [("variants_w123_gemma.png", "Figure Gemma"), ("variants_w123_mistral.png", "Figure Mistral"),
          ("variants_w123_qwen3_32b.png", "Figure Qwen3 32B"), ("variants_w123.png", "Figure all three")]
BASIS = "Base: 3 wordings  ·  variants: wording 1"
SOURCE = ("Shaded: the base prompt in all 3 wordings. Below: the 21 score variants, wording 1 only. 4,200 answers per "
          "prompt version and model. Paired permutation test against base, wording 1.")
NOTE = ("FIGURE: four images. Gemma alone shows first; click 1: Mistral alone, click 2: Qwen3 32B alone, click 3: all "
        "three together. Base prompt, gap between the 21 per wording (Gemma / Mistral / Qwen3 32B): wording 1: "
        "0.38 / 2.08 / 0.98; wording 2: 1.26 / 1.20 / 1.00; wording 3: 1.00 / 0.68 / 1.36. The variants ran in "
        "wording 1 only, so compare each variant with base wording 1. Figure: python -m pipeline.analysis.variants_layers.")
P = "http://schemas.openxmlformats.org/presentationml/2006/main"


def _set_text(shape, value):
    """Replace a text box's text, keeping the first run's formatting."""
    para = shape.text_frame.paragraphs[0]
    for extra in shape.text_frame.paragraphs[1:]:
        extra._p.getparent().remove(extra._p)
    runs = para.runs
    runs[0].text = value
    for r in runs[1:]:
        r._r.getparent().remove(r._r)


def _click(ctn, spid):
    """One click: the shape fades in (preset 10, 0.4 s)."""
    return (f'<p:par><p:cTn id="{ctn}" fill="hold"><p:stCondLst><p:cond delay="indefinite"/></p:stCondLst>'
            f'<p:childTnLst><p:par><p:cTn id="{ctn + 1}" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst>'
            f'<p:childTnLst><p:par><p:cTn id="{ctn + 2}" presetID="10" presetClass="entr" presetSubtype="0" '
            f'fill="hold" nodeType="clickEffect"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>'
            f'<p:set><p:cBhvr><p:cTn id="{ctn + 3}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/>'
            f'</p:stCondLst></p:cTn><p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl><p:attrNameLst>'
            f'<p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr><p:to><p:strVal val="visible"/>'
            f'</p:to></p:set><p:animEffect transition="in" filter="fade"><p:cBhvr><p:cTn id="{ctn + 4}" dur="400"/>'
            f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cBhvr></p:animEffect></p:childTnLst></p:cTn></p:par>'
            f'</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par>')


def _timing(spids):
    clicks = "".join(_click(3 + 5 * i, spid) for i, spid in enumerate(spids))
    xml = (f'<p:timing xmlns:p="{P}"><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot">'
           f'<p:childTnLst><p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq">'
           f'<p:childTnLst>{clicks}</p:childTnLst></p:cTn><p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl>'
           f'<p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst><p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl>'
           f'<p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq></p:childTnLst></p:cTn></p:par></p:tnLst>'
           f'</p:timing>')
    return etree.fromstring(xml)


def apply(slide):
    names = {sh.name: sh for sh in slide.shapes}
    if "Figure all three" in names:
        return slide
    old = names["Picture 6"]
    left, top, width = old.left, old.top, old.width
    old._element.getparent().remove(old._element)
    pics = []
    for file, name in IMAGES:
        pic = slide.shapes.add_picture(str(FIG / file), left, top, width=width)
        pic.name = name
        pics.append(pic)
    sld = slide._element
    for t in sld.findall(qn("p:timing")):
        sld.remove(t)
    timing = _timing([p.shape_id for p in pics[1:]])
    after = sld.find(qn("p:transition"))
    if after is None:
        after = sld.find(qn("p:clrMapOvr"))
    after.addnext(timing)
    _set_text(names["Basis text"], BASIS)
    _set_text(names["Source"], SOURCE)
    slide.notes_slide.notes_text_frame.add_paragraph().text = NOTE
    return slide


def main(path):
    prs = Presentation(path)
    hits = [s for s in prs.slides if any(sh.name == "Title 1" and sh.text_frame.text == TITLE for sh in s.shapes)]
    if len(hits) != 1:
        sys.exit(f"{path}: {len(hits)} slides titled '{TITLE}'")
    apply(hits[0])
    prs.save(path)
    print(f"{path}: slide {list(prs.slides).index(hits[0]) + 1} updated")


if __name__ == "__main__":
    main(sys.argv[1])
