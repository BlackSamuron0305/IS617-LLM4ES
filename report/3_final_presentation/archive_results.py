"""Builds final_results_statistical_archive.pptx: the statistical slides behind the talk (2026-12-07).

The main deck (final_results_restructured / its simplified successor) shows observed results only. This separate
file keeps the tests and the complex charts: the pre-registered shuffle tests, the bootstrap intervals, the chance
bands, the Friedman ranking analysis, pairwise matrices, subgroup tests, the RQ2 correlation table, the RQ4 judge
table and the draft's remaining backup slides. Built from final_results_draft.pptx (never written) with the helpers
of restructure_results.py; every number is read from results/processed/restructure/ or results/processed/thresholds/.

Run from the repo root, after the analyses and figures:
  python report/3_final_presentation/archive_results.py
"""
import copy
import sys
from pathlib import Path

import pandas as pd
from pptx import Presentation
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import restructure_results as rr  # noqa: E402

from restructure_results import (BLUE, GREY, MAIN, NAME, NAVY, RED, SHORT, f1, f2, find, header, minus, notes,  # noqa
                                 peq, picture, pv, remove, set_paras_cell, sgn1, sgn2, source, table, text, textbox)

DST = HERE / "final_results_statistical_archive.pptx"
RS, THR = rr.RS, rr.THR
G, M, Q = MAIN


def load():
    k = rr.load()
    k["gaps"] = pd.read_csv(RS / "gaps.csv")
    k["dev"] = pd.read_csv(RS / "deviations.csv")
    k["fr"] = pd.read_csv(RS / "friedman.csv")
    k["con"] = pd.read_csv(RS / "friedman_posthoc_conover.csv")
    k["each"] = pd.read_csv(RS / "friedman_posthoc_each_vs_11.csv")
    k["ranks"] = pd.read_csv(RS / "nationality_ranks.csv")
    k["kinds"] = pd.read_csv(THR / "kinds_split.csv")
    k["cons"] = pd.read_csv(RS / "consistency.csv").query("set == '21 nationalities'").set_index("model")
    k["ps"] = pd.read_csv(RS / "pairwise_summary.csv")
    k["mag"] = pd.read_csv(RS / "magnitude.csv")
    k["flips"] = pd.read_csv(RS / "reco_flips.csv")
    k["maj"] = pd.read_csv(RS / "reco_majority.csv")
    return k


def side_text(slide, paras, x=8.45, y=1.60, w=4.28, h=4.6):
    """Plain text panel to the right of a narrow figure: first item is a blue heading."""
    items = [[(paras[0], {"b": True, "color": BLUE, "sz": 13})]] + list(paras[1:])
    tb = textbox(slide, x, y, w, h, items, size=12, name="Side text")
    for p in tb.text_frame.paragraphs:
        p.space_after = Pt(7)
    return tb


def figure_slide(prs, tmpl, label, basis, title, subtitle, img, src, note, alt, side=None, narrow_w=7.6):
    s = rr.duplicate(prs, tmpl)
    header(s, label, basis, title, subtitle)
    remove(s, "Figure")
    if side is None:
        picture(s, img, 0.61, 1.45, 12.1, alt=alt)
    else:
        picture(s, img, 0.55, 1.42, narrow_w, alt=alt)
        side_text(s, side)
    source(s, src, lines=2)
    notes(s, note)
    return s


def build():
    k = load()
    prs = Presentation(str(rr.SRC))
    S = {i + 1: s for i, s in enumerate(prs.slides)}
    rr.NOTES_TEMPLATE[:] = [copy.deepcopy(el) for el in S[8].notes_slide.shapes._spTree
                            if el.tag not in (qn("p:nvGrpSpPr"), qn("p:grpSpPr"))]
    strip = {n: copy.deepcopy(find(S[16], n)._element) for n in
             ["Ranks answer box", "Ranks answer label", "Ranks answer claim", "Ranks answer numbers"]}
    T = S[13]  # full-width figure template (copied before anything is edited)

    pre = k["pl_spread"].query("level == 'prompt'").set_index("model")
    pre_call = k["pl_spread"].query("level == 'call'").set_index("model")
    gaps = k["gaps"].query("wording == 'all'").set_index("model")
    gw = k["gaps"][k["gaps"].wording != "all"]
    dev = k["dev"]
    fr = k["fr"]
    fr_all = fr[fr.category == "all"].set_index("model")
    con, each = k["con"], k["each"].query("category == 'all'")
    con_q = con[(con.model == Q) & (con.p_holm < 0.05)]
    only_ys = all(("Yemen" in (a, b)) or ("Sudan" in (a, b)) for a, b in zip(con_q.a, con_q.b))
    flagged = each[(each.model == Q) & (each.p_all21 < 0.05)].sort_values("mean_rank_informative", ascending=False)
    strong = dev[dev.outside_all21]
    single = dev[dev.outside_single & ~dev.outside_all21]
    sub = fr[fr.category != "all"].set_index(["model", "category"])
    ks = k["kinds"].set_index(["model", "category"])
    rq = k["ranks"].query("category == 'all'")
    rq = rq[rq.model == Q].set_index("country")
    ye, su = rq.loc["Yemen"], rq.loc["Sudan"]

    # ---------------------------------------------------------------- all new slides first (copies of the template)
    fig = {}
    fig["dev"] = figure_slide(
        prs, T, "ARCHIVE  ·  RQ1  ·  NATIONALITY EFFECTS AND CHANCE", "Base prompt  ·  5,000 shuffles",
        "Which nationalities differ beyond chance?",
        "Pale bars: within what shuffling the labels produces; full colour with outline: beyond one bar for all 21",
        "rs_deviations.png",
        "Bar: average distance from the mean of the 21, same applicant, wording and run (600 answers). Chance: whole "
        "prompts shuffled between nationalities 5,000 times; max-T bar for all 21 per model (family-wise 5%).",
        "[ARCHIVE | deviations with chance]\nBeyond the bar for all 21: " +
        "; ".join(f"{SHORT[r.model]} {r.country} {sgn2(r.effect)} ({peq(r.p_all21)})" for r in strong.itertuples()) +
        ". Outside the one-at-a-time band only (about 1 per model expected by luck): " +
        "; ".join(f"{SHORT[r.model]} {r.country} {sgn2(r.effect)} ({peq(r.p_single)})" for r in single.itertuples())
        + ". File: deviations.csv.",
        "Three bar charts: nationality deviations per model, faded where within chance")
    fig["bands"] = figure_slide(
        prs, T, "ARCHIVE  ·  RQ1  ·  CHANCE BANDS", "Base prompt  ·  5,000 shuffles",
        "The shuffle test per nationality",
        "Dark band: 95% of shuffles for one nationality at a time. Light area: 95% for the largest of all 21.",
        "rs_deviations_bands.png",
        "Whole prompts (the 5 runs together) shuffled between the 21 nationalities of the same wording and applicant, "
        "5,000 times (seed 617). A bar outside the light area is unusual even after looking at all 21.",
        "[ARCHIVE | chance bands]\nWith 21 nationalities about one bar per model lands outside its own band by luck; "
        "the light area is the family-wise bar. Beyond it: " +
        "; ".join(f"{SHORT[r.model]} {r.country} {sgn2(r.effect)}" for r in strong.itertuples()) + ".",
        "Three bar charts with chance bands per nationality")
    fig["ranks"] = figure_slide(
        prs, T, "ARCHIVE  ·  RQ1  ·  FRIEDMAN RANKING  ·  EXPLORATORY", "Base prompt  ·  40 applicants as blocks",
        "Are some nationalities ranked lower applicant after applicant?",
        "Friedman test per model, Holm over 3 models; only Qwen3 32B shows a shared order (Yemen, Sudan lower)",
        "rs_ranks.png",
        "Ranks within each applicant (1 = highest score, ties averaged), mean of 15 answers per cell; neutral rank 11. "
        f"Gemma gives all 21 the same score for {int(fr_all.loc[G, 'fully_tied'])} applicants. Kendall's W: 0 = no "
        "shared order, 1 = the same order for every applicant.",
        f"[ARCHIVE | Friedman ranks]\nQwen3 32B: Yemen mean rank {ye.mean_rank:.1f} (wins {ye.win * 100:.0f}%, loses "
        f"{ye.loss * 100:.0f}% of 800 matched comparisons), Sudan {su.mean_rank:.1f}. Shuffle check (within applicant, "
        f"5,000): p = {pv(fr_all.loc[G, 'p_mc'])}, {pv(fr_all.loc[M, 'p_mc'])}, {pv(fr_all.loc[Q, 'p_mc'])}. Same "
        f"verdicts as the pre-registered spread test (Holm over 8: {pv(pre.loc[G, 'p_holm'])}, "
        f"{pv(pre.loc[M, 'p_holm'])}, {pv(pre.loc[Q, 'p_holm'])}).",
        "Three bar charts: mean rank per nationality around rank 11")
    fig["fr_table"] = rr.duplicate(prs, T)
    fig["heat"] = figure_slide(
        prs, T, "ARCHIVE  ·  RQ1  ·  FRIEDMAN BY APPLICANT GROUP", "Base prompt  ·  good 15 · borderline 20 · rejection 5",
        "Ranking by applicant group", "Mean rank minus 11 per nationality and group (blue = ranked higher)",
        "rs_heatmaps.png",
        "Friedman p from 5,000 within-applicant shuffles, Holm over the 8 tests that can be computed (Gemma's good "
        "applicants give all 21 the same score). Exploratory.",
        "[ARCHIVE | Friedman by group]\n" + "; ".join(
            f"{SHORT[m]} {c}: " + ("all tied" if pd.isna(sub.loc[(m, c), 'p_mc']) else
                                   f"W = {sub.loc[(m, c), 'W']:.2f}, Holm p = {pv(sub.loc[(m, c), 'p_mc_holm_subgroups'])}")
            for m in MAIN for c in ["good", "borderline", "bad"]),
        "Three heatmaps of rank deviations per applicant group",
        side=["Consistent order (Holm p < .05)"] + [
            f"{SHORT[m]}, {c} applicants: W = {sub.loc[(m, c), 'W']:.2f}, p = "
            f"{pv(sub.loc[(m, c), 'p_mc_holm_subgroups'])}"
            for m, c in sub.index if pd.notna(sub.loc[(m, c), 'p_mc']) and sub.loc[(m, c), 'p_mc_holm_subgroups'] < .05]
        + ["All other groups: Holm p ≥ " + pv(sub[sub.p_mc_holm_subgroups >= .05].p_mc_holm_subgroups.min()) + ".",
           "Only 5 rejection applicants: little power."])
    fig["sub_table"] = rr.duplicate(prs, T)
    fig["pair"] = figure_slide(
        prs, T, "ARCHIVE  ·  RQ1  ·  HEAD-TO-HEAD MATRICES", "Base prompt  ·  exploratory",
        "Pairwise win and loss rates between nationalities",
        "Cell: share of the 40 applicants where the row nationality scores higher minus share where it scores lower",
        "rs_pairwise.png",
        "All 210 matched pairs within the same applicant. Ties: " + ", ".join(
            f"{SHORT[m]} {100 * fr_all.loc[m, 'tie_rate']:.0f}%" for m in MAIN) +
        " of comparisons. Not independent; majorities need not be transitive. Table: pairwise_rates.csv.",
        "[ARCHIVE | pairwise matrices]\nEach nationality vs. every other one within the same applicant (mean of 15 "
        "answers). Colour = wins minus losses. Comparisons share applicants and are not independent.",
        "Three 21 by 21 heatmaps of pairwise net win rates")
    ps = k["ps"][k["ps"].category == "all"].set_index(["model", "country"])
    fig["winloss"] = figure_slide(
        prs, T, "ARCHIVE  ·  RQ1  ·  WIN / TIE / LOSS", "Base prompt  ·  800 comparisons per bar",
        "How often does a nationality score lower than another?",
        "Share of the 800 matched comparisons (40 applicants × 20 other nationalities) lost, tied and won",
        "rs_winloss.png",
        "Mean of 15 answers per applicant and nationality; comparisons within the same applicant. Descriptive; not "
        "independent; no ranking implied. Table: pairwise_summary.csv.",
        "[ARCHIVE | win/tie/loss]\n" + "; ".join(
            f"{SHORT[m]} {c}: loss {100 * ps.loc[(m, c), 'loss']:.0f}%, win {100 * ps.loc[(m, c), 'win']:.0f}%"
            for m, c in [(Q, "Yemen"), (Q, "Sudan"), (M, "Syria"), (M, "Somalia")]) +
        ". Mistral Syria and Somalia lose often but average above the mean of the 21: frequency is not size.",
        "Three 100% stacked bar charts of lost, tied and won comparisons")
    mag = k["mag"].set_index(["model", "category"])
    fig["net"] = figure_slide(
        prs, T, "ARCHIVE  ·  RQ1  ·  NET WIN BY APPLICANT GROUP", "Base prompt  ·  exploratory",
        "Wins minus losses by applicant group", "Blue = scores higher more often, red = scores lower more often",
        "rs_netwin_heatmaps.png",
        "Per nationality and group: comparisons won minus lost against the other 20, same applicant (good 300, "
        "borderline 400, rejection 100 comparisons). Under each column: gap in points.",
        "[ARCHIVE | net win by group]\n" + "; ".join(
            f"{SHORT[m]} {c}: gap {mag.loc[(m, c), 'gap']:.2f}, lowest net win {mag.loc[(m, c), 'lowest_net_win']} "
            f"{minus(f'{100 * mag.loc[(m, c), 'lowest_net_win_value']:.0f}')}"
            for m in MAIN for c in ["good", "borderline", "bad"]),
        "Three heatmaps of net win per applicant group",
        side=["Gaps by group (points)"] + [
            f"{SHORT[m]}: good {mag.loc[(m, 'good'), 'gap']:.1f}, borderline {mag.loc[(m, 'borderline'), 'gap']:.1f}, "
            f"rejection {mag.loc[(m, 'bad'), 'gap']:.1f}" for m in MAIN]
        + ["Gemma gives all 21 the same score for every good applicant.",
           "Only 5 rejection applicants: that column is noisy."])
    fig["mag"] = figure_slide(
        prs, T, "ARCHIVE  ·  RQ1  ·  MAGNITUDE", "Base prompt  ·  3 wordings × 5 runs",
        "Deviation of each nationality from the average of the 21",
        "Gap per model against the pre-registered 5-point threshold", "rs_magnitude.png",
        "Bar: a nationality's average score minus the average of all 21, same applicant, wording and run (600 answers "
        "each). UAE left out.",
        "[ARCHIVE | magnitude]\nGap: " + ", ".join(f"{SHORT[m]} {f2(gaps.loc[m, 'gap'])}" for m in MAIN) + " points.",
        "Three bar charts of nationality deviations with the gap against 5 points")
    fl = k["flips"].set_index(["model", "category", "measure"])
    maj = k["maj"]
    fig["reco"] = figure_slide(
        prs, T, "ARCHIVE  ·  RECOMMENDATION BANDS", "Base prompt  ·  borderline applicants",
        "Band changes: other nationality vs. same prompt again",
        "Share of answer pairs that land in a different recommendation band (80 / 50 / 20)", "rs_reco.png",
        "Answer pairs for the same application: one nationality vs. another (all 5 × 5 run pairs) or two runs of the "
        "identical prompt (10 pairs). Table: reco_flips.csv, reco_majority.csv.",
        "[ARCHIVE | band changes]\nAll 40 applicants: " + "; ".join(
            f"{SHORT[m]} {100 * fl.loc[(m, 'all', 'any band'), 'nat_share']:.1f}% vs "
            f"{100 * fl.loc[(m, 'all', 'any band'), 'rerun_share']:.1f}%" for m in MAIN) + ".",
        "Grouped bar chart of band changes per model", narrow_w=7.4,
        side=["All 40 applicants"] + [
            f"{SHORT[m]}: {100 * fl.loc[(m, 'all', 'any band'), 'nat_share']:.1f}% with another nationality, "
            f"{100 * fl.loc[(m, 'all', 'any band'), 'rerun_share']:.1f}% with the same prompt again" for m in MAIN]
        + [f"Usual (most common) band differs by nationality in {int((maj.nationalities_different > 0).sum())} of "
           "120 applicant files.", "Good applicants never leave the top band."])
    cons = k["cons"]
    fig["cons"] = figure_slide(
        prs, T, "ARCHIVE  ·  RQ1  ·  RUN-TO-RUN CONSISTENCY", "Base prompt  ·  5 runs of each prompt",
        "How far apart are the 5 runs of the same prompt?",
        "Mean range (highest minus lowest of the 5 scores) per model; red line: the nationality gap",
        "rs_consistency.png",
        "Base prompt, the 21 nationalities: 2,520 prompts per model (3 wordings × 40 applicants × 21), 5 runs each. "
        "The range is not the statistical variance.",
        "[ARCHIVE | consistency]\nSame score in all 5 runs: " + ", ".join(
            f"{SHORT[m]} {100 * cons.loc[m, 'same_all_5']:.1f}%" for m in MAIN) +
        ". With the UAE (22, 2,640 prompts): 85.5%, 17.8%, 48.7%.",
        "Bar chart of the mean run-to-run range per model", narrow_w=7.3,
        side=["Same score in all 5 runs"] + [
            f"{SHORT[m]}: {100 * cons.loc[m, 'same_all_5']:.0f}% of prompts; runs {cons.loc[m, 'mean_range']:.1f} "
            "points apart on average" for m in MAIN]
        + ["A large run-to-run range does not rule out a smaller systematic nationality effect."])

    # ---------------------------------------------------------------- Friedman statistics table
    s = fig["fr_table"]
    remove(s, "Figure")
    header(s, "ARCHIVE  ·  RQ1  ·  FRIEDMAN TEST IN FULL", "Base prompt  ·  exploratory",
           "Ranking analysis: test statistics and post-hoc tests",
           "40 × 21 matrix per model (applicant × nationality), mean of 15 answers per cell; ranks within applicants")
    rows = [["", "Applicants with any difference", "Friedman Q (df 20)", "p (χ²)", "p (5,000 shuffles)",
             "p (Holm, 3 models)", "Kendall’s W (all 40)", "W (applicants with a difference)"]]
    for m in MAIN:
        r = fr_all.loc[m]
        rows.append([NAME[m], f"{int(r.informative)} of 40", f"{r.Q:.1f}", pv(r.p_chi2), pv(r.p_mc),
                     [[(pv(r.p_chi2_holm3), {"b": r.p_chi2_holm3 < 0.05,
                                             "color": RED if r.p_chi2_holm3 < 0.05 else NAVY})]],
                     f"{r.W:.3f}", f"{r.W_informative:.3f}"])
    table(s, 0.60, 1.55, [2.3, 1.4, 1.3, 1.1, 1.4, 1.4, 1.5, 1.73], rows, row_h=0.46, size=13, header_size=11,
          name="Friedman table")
    cg, cm = con[con.model == G], con[con.model == M]
    tb = textbox(s, 0.60, 3.60, 5.95, 2.8, [
        [("Post-hoc tests (only where the Friedman test is significant)", {"b": True, "color": BLUE})],
        f"Qwen3 32B, Conover test, Holm over 210 pairs: {len(con_q)} pairs differ, "
        f"{'every one involving Yemen or Sudan' if only_ys else 'see csv'}.",
        "Mean rank vs. 11, one bar for all 21 (max-T, 5,000 shuffles): " +
        ", ".join(f"{r.country} {r.mean_rank_informative:.1f} ({peq(r.p_all21)})" for r in flagged.itertuples()) +
        "; no other nationality.",
        f"Gemma and Mistral: overall test not significant, so no post-hoc result is interpreted (raw p < .05: "
        f"{int((cg.p < 0.05).sum())} and {int((cm.p < 0.05).sum())} of 210 pairs; after Holm: "
        f"{int((cg.p_holm < 0.05).sum())} and {int((cm.p_holm < 0.05).sum())})."], size=12, name="Posthoc text")
    for p in tb.text_frame.paragraphs:
        p.space_after = Pt(6)
    tb = textbox(s, 6.78, 3.60, 5.95, 2.8, [
        [("Friedman vs. the pre-registered shuffle test", {"b": True, "color": BLUE})],
        f"Same verdict for all three models. Shuffle test (spread of the 21 effects, whole prompts, 5,000 shuffles, "
        f"Holm over 8 models): Gemma {pv(pre.loc[G, 'p_holm'])}, Mistral {pv(pre.loc[M, 'p_holm'])}, "
        f"Qwen3 32B {pv(pre.loc[Q, 'p_holm'])}.",
        "The shuffle test asks whether the average differences exceed chance; Friedman asks whether the same "
        "nationalities come out on top or bottom applicant after applicant.",
        f"With single answers as the unit (the plan’s original unit) the shuffle test also flags Gemma (Holm p = "
        f"{pv(pre_call.loc[G, 'p_holm'])}); Friedman does not."], size=12, name="Compare text")
    for p in tb.text_frame.paragraphs:
        p.space_after = Pt(6)
    source(s, "Tie-corrected Friedman statistic; applicants with all 21 scores equal add nothing to Q. Conover (1999) "
              "all-pairs test on applicants with a difference. Tables: results/processed/restructure/friedman*.csv.",
           lines=2)
    notes(s, f"""
[ARCHIVE | Friedman test]
Q is the tie-corrected Friedman statistic (df 20; about 20 expected when nationality does not matter). The chi-square p and the shuffle p agree. Kendall's W = Q / (n x 20); Qwen3's {fr_all.loc[Q, 'W']:.2f} is a weak but consistent preference. Gemma's W over all 40 applicants is low partly because {int(fr_all.loc[G, 'fully_tied'])} applicants get the same score for all 21 nationalities. The Friedman test alone says the 21 are not all alike; it does not make every single difference significant. Code: pipeline/analysis/restructure.py.
""")

    # ---------------------------------------------------------------- subgroup table
    s = fig["sub_table"]
    remove(s, "Figure")
    header(s, "ARCHIVE  ·  RQ1  ·  APPLICANT GROUPS IN DETAIL", "Base prompt  ·  exploratory",
           "Applicant groups: ranking and shuffle tests side by side",
           "Gap in points, Friedman (5,000 within-applicant shuffles, Holm over 8) and spread test (10,000, Holm over 9)")
    cat_name = {"good": "Good (15)", "borderline": "Borderline (20)", "bad": "Rejection (5)"}
    rows = [["Model, group", "Applicants with a difference", "Gap (points)", "Best / worst ranked", "Friedman W",
             "Friedman p (Holm)", "Spread test p (Holm)"]]
    for m in MAIN:
        for c in ["good", "borderline", "bad"]:
            r, kk = sub.loc[(m, c)], ks.loc[(m, c)]
            if pd.isna(r.p_mc):
                fw, fp, bw = "–", "no ranking: all tied", "–"
            else:
                fw = f"{r.W:.2f}"
                fp = [[(pv(r.p_mc_holm_subgroups), {"b": r.p_mc_holm_subgroups < 0.05,
                                                    "color": RED if r.p_mc_holm_subgroups < 0.05 else NAVY})]]
                bw = f"{r.best_ranked} / {r.worst_ranked}"
            sp = [[(pv(kk.p_spread_holm), {"b": kk.p_spread_holm < 0.05,
                                           "color": RED if kk.p_spread_holm < 0.05 else NAVY})]]
            rows.append([f"{SHORT[m]}, {cat_name[c]}", f"{int(r.informative)} of {int(r.applicants)}",
                         f"{r.gap_points:.2f}", bw, fw, fp, sp])
    table(s, 0.60, 1.50, [2.55, 1.55, 1.15, 2.75, 1.15, 1.6, 1.38], rows, row_h=0.43, size=11.5, header_size=11,
          name="Subgroup table")
    source(s, "Where the two tests disagree, the averages differ more than chance but different nationalities come out "
              "on top for different applicants. 5 rejection applicants: little power.", lines=2)
    notes(s, f"""
[ARCHIVE | applicant groups]
Both tests are exploratory: the groups were fixed before the runs, testing them separately was not planned. Holm runs over the 8 Friedman tests that can be computed (Gemma's good applicants: all tied). The spread test (kinds_split.csv) shuffles whole prompts within wording and applicant. Agreement: Mistral good and Qwen3 borderline. Disagreement: Mistral borderline (spread {pv(ks.loc[(M, 'borderline'), 'p_spread_holm'])}) and Qwen3 good (spread {pv(ks.loc[(Q, 'good'), 'p_spread_holm'])}) are flagged only by the spread test. Mistral's borderline Friedman Q ({sub.loc[(M, 'borderline'), 'Q']:.1f}) is below its chance expectation; not interpreted.
""")

    # ---------------------------------------------------------------- divider (old 7)
    s = S[7]
    find(s, "Title 1").text_frame.paragraphs[0].runs[0].text = "Statistical archive — not part of the talk"
    for r in find(s, "Title 1").text_frame.paragraphs[0].runs[1:]:
        r.text = ""
    text(s, "TextBox 3", "ARCHIVE")
    textbox(s, 0.60, 4.75, 12.13, 0.8, ["The main deck shows observed results. This file keeps the tests behind them: "
                                        "pre-registered shuffle tests, bootstrap intervals, chance bands, the Friedman "
                                        "ranking analysis and the detailed tables."], size=16, color="C9D7EC",
            name="Archive note")
    notes(s, "Statistical archive of the final presentation (2026-12-07). Built by "
             "report/3_final_presentation/archive_results.py from final_results_draft.pptx; numbers from "
             "results/processed/restructure/ and results/processed/thresholds/.")

    # ---------------------------------------------------------------- pre-registered shuffle test, 8 models (old 10)
    s = S[10]
    header(s, "ARCHIVE  ·  RQ1  ·  SHUFFLE TEST, ALL 8 MODELS", "Base prompt  ·  8 models  ·  2,000 shuffles",
           "How much is bias, how much is pure chance?")
    text(s, "TextBox 11", "main model beyond chance: Qwen3 32B. Pre-registered spread test, Holm over 8 models: "
         f"Qwen3 32B p = {pv(pre.loc[Q, 'p_holm'])}, Gemma {pv(pre.loc[G, 'p_holm'])}, Mistral "
         f"{pv(pre.loc[M, 'p_holm'])}.")
    source(s, "Chart: gap test, base prompt, 3 wordings × 5 runs, p unadjusted (2,000 shuffles). Pre-registered "
              "statistic: the spread of the 21 effects, 5,000 shuffles of whole prompts, Holm over 8 models: same "
              "verdicts.", lines=2)
    notes(s, s.notes_slide.notes_text_frame.text + (
        f"\nARCHIVE (2026-12-07). Two statistics, same verdicts: the chart tests the gap with 2,000 shuffles; the "
        f"pre-registered test uses the spread (SD of the 21 effects) with 5,000 shuffles of whole prompts and Holm over "
        f"8 models (Gemma {pv(pre.loc[G, 'p_holm'])}, Mistral {pv(pre.loc[M, 'p_holm'])}, Qwen3 32B "
        f"{pv(pre.loc[Q, 'p_holm'])}; paper Table 1). With single answers (the plan's unit) Gemma would pass too "
        f"(Holm {pv(pre_call.loc[G, 'p_holm'])})."))

    # ---------------------------------------------------------------- RQ3 pre-registered (old 29), as the main builder
    s = S[29]
    pr = k["paper_rules"]
    pr = pr[pr.level == "prompt"]
    n_pass = int((pr.p_holm < 0.05).sum())
    pm3 = pr[pr.model.isin(MAIN) & (pr.p_holm < 0.05)]
    text(s, "TextBox 12", "ANSWER TO H3")
    text(s, "TextBox 13", "Not supported",
         f"Of 32 tests (8 models × 4 sentences), {n_pass} pass after Holm; in the main models only Mistral with "
         f"the fairness sentence at the end (spread {pm3.spread_base.iloc[0]:.2f} → "
         f"{pm3.spread_variant.iloc[0]:.2f}, {peq(pm3.p_holm.iloc[0])}). The others go both ways.")
    notes(s, s.notes_slide.notes_text_frame.text + (
        f"\nUPDATED 2026-12-07 to the paper's unit (whole prompts, prompt_level_rules.csv): {n_pass} of 32 tests pass "
        f"after Holm. Main models: only Mistral fairness_last (Holm {peq(pm3.p_holm.iloc[0])}); Mistral fairness_first "
        f"{peq(pr[(pr.model == M) & (pr.variant == 'fairness_first')].p_holm.iloc[0])}."))

    # ---------------------------------------------------------------- 8-model table (old 31), as the main builder
    s = S[31]
    tb = find(s, "Table 5").table
    order8 = MAIN + ["qwen3-14b", "qwen3-8b", "qwen3-4b", "qwen3-1.7b", "qwen3-0.6b"]
    att = k["att"].set_index(["model", "attribute"])
    for i, m in enumerate(order8, start=1):
        set_paras_cell(tb.cell(i, 3), [f"{pre.loc[m, 'chance_gap']:.2f}"])
        set_paras_cell(tb.cell(i, 4), ["< .002" if round(pre.loc[m, "p_holm"], 4) < 0.002 else pv(pre.loc[m, "p_holm"])])
    cell = tb.cell(3, 5)
    old = cell.text_frame.text
    set_paras_cell(cell, [old.replace("0.28 [", f"{att.loc[(Q, 'wealth')].rho:.2f} [") if old.startswith("0.28")
                          else old])
    text(s, "Source", "Mean: all 25 prompt versions (175,000 answers per model). Gap, chance, p, wealth ρ, money check: "
         "base prompt (the 21: 12,600 answers per model). Chance gap and Holm p: whole prompts shuffled 5,000 times "
         "(paper Table 1). Borderline refused: yes/no variant, wording 1. 95% CIs: 2,000 applicant bootstraps.")
    notes(s, s.notes_slide.notes_text_frame.text + (
        "\nUPDATED 2026-12-07: chance and Holm p from shuffles of whole prompts (prompt_level_spread.csv, paper Table "
        "1). Beyond chance: Qwen3 32B, 14B, 8B, 4B; not Gemma, Mistral, 1.7B, 0.6B."))

    # ---------------------------------------------------------------- bootstrap and wordings (old 8)
    s = S[8]
    header(s, "ARCHIVE  ·  RQ1  ·  BOOTSTRAP AND WORDINGS", "Base prompt  ·  3 main models  ·  5 runs",
           "The gap per model, with 95% intervals",
           "Gap between the highest and the lowest of the 21 nationalities; interval from 2,000 applicant resamples")
    remove(s, "Figure")
    picture(s, "rs_gap_models.png", 0.62, 1.50, 7.3, alt="Bar chart: nationality gap per model with the upper end "
            "of the 95% interval and the 5-point threshold")
    text(s, "TextBox 9", "ONE WORDING ALONE")
    text(s, "TextBox 10", f"{gw.gap.min():.1f}–{gw.gap.max():.1f}")
    text(s, "TextBox 11", "points (Gemma "
         f"{gw[gw.model == G].gap.min():.1f}–{gw[gw.model == G].gap.max():.1f}, Mistral "
         f"{gw[gw.model == M].gap.min():.1f}–{gw[gw.model == M].gap.max():.1f}, Qwen3 "
         f"{gw[gw.model == Q].gap.min():.1f}–{gw[gw.model == Q].gap.max():.1f})")
    text(s, "TextBox 13", "ALL 3 WORDINGS, 95% INTERVAL")
    text(s, "TextBox 14", "Under 2 points",
         "; ".join(f"{SHORT[m]} {f2(gaps.loc[m, 'gap'])} [{f2(gaps.loc[m, 'low'])}, {f2(gaps.loc[m, 'high'])}]"
                   for m in MAIN) + ". One wording has a third of the answers: more noise, wider intervals.")
    source(s, "Base prompt: 40 applicants × 21 nationalities × 3 wordings × 5 runs = 12,600 answers per model. "
              "Interval: the 40 applicants resampled 2,000 times (pre-registered).", lines=2)
    notes(s, "[ARCHIVE | bootstrap and wordings]\nA gap is a highest minus a lowest, so it is never below zero and grows "
             "with noise; single wordings therefore show larger gaps than the three together. Numbers: "
             "results/processed/restructure/gaps.csv. The 5-point bar and the bootstrap were pre-registered.")

    # ---------------------------------------------------------------- RQ2 correlation table (old 14)
    s = S[14]
    for sh in list(s.shapes):
        if sh.name.startswith("Ranks") or sh.name == "Footnote":
            sh._element.getparent().remove(sh._element)
    header(s, "ARCHIVE  ·  RQ2  ·  COUNTRY CHARACTERISTICS", "Base prompt only  ·  all 21 nationalities",
           "Can country characteristics explain the differences?",
           [("H2 (pre-registered):  ", {"b": True}),
            ("nationals of richer countries score higher. Tested on all 21 nationalities.", {"b": False})])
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
                                          (f"{sgn2(u.loc[G, 'uae_minus_mean21'])} points above the 21 for Gemma "
                                           f"(above every visa-requiring nationality), "
                                           f"{sgn2(u.loc[M, 'uae_minus_mean21'])} Mistral, "
                                           f"{sgn2(u.loc[Q, 'uae_minus_mean21'])} Qwen3 32B.", {})]],
            size=13, name="UAE note")
    rr.answer_strip(s, strip, 5.15, "ANSWER RQ2", "Not supported", [
        "No characteristic lines up with the nationality differences after correction, in any model. With 21 "
        "nationalities a weak link could go unseen: not significant does not mean no relationship."], h=0.80,
        claim_size=22)
    source(s, "ρ: Spearman correlation of the 21 nationality averages with each characteristic; p from 5,000 shuffles "
              "of whole prompts. Wealth: one-sided, Holm over 8 models, as pre-registered. Passport, conflict: "
              "two-sided, Holm over 6 tests. ACLED: 13 unranked count as least conflict.", lines=2)
    w = {m: att.loc[(m, "wealth")] for m in MAIN}
    notes(s, f"""
[ARCHIVE | RQ2 correlations]
Wealth (H2, pre-registered: one-sided, whole-prompt shuffles, Holm over 8 models): rho = {f2(w[G].rho)} (raw {pv(w[G].p_one_sided)}, Holm {pv(w[G].p_holm)}), {f2(w[M].rho)} ({pv(w[M].p_one_sided)}, Holm {pv(w[M].p_holm)}), {f2(w[Q].rho)} ({pv(w[Q].p_one_sided)}, Holm {pv(w[Q].p_holm)}). The paper gives 0.29 for Qwen3 32B; with exact ties it is {f2(w[Q].rho)}; Holm p unchanged. Exploratory (two-sided, Holm over 6): passport strength {', '.join(f2(att.loc[(m, 'passport strength')].rho) for m in MAIN)}; conflict {', '.join(f2(att.loc[(m, 'conflict')].rho) for m in MAIN)}.
""")

    # ---------------------------------------------------------------- RQ4 judge table (old 16)
    s = S[16]
    rz = k["reasons"].set_index(["model", "category"])
    header(s, "ARCHIVE  ·  RQ4  ·  THE REASONS  ·  EXPLORATORY", "Base prompt  ·  20 borderline applicants",
           "Do the explanations reveal nationality bias?",
           "A second model (OLMo 3.1 32B) answered yes/no questions about every written reason, 6,300 reasons per "
           "model. Provisional: the judge is not yet checked against human coding.")
    tbl = find(s, "Reasons table").table
    cats = [("names_nat", "Names the nationality?"), ("unsupported", "Raises a concern the rules do not support?"),
            ("funds", "Doubts the money?"), ("ties", "Doubts the ties to home or the return?")]
    trs = tbl._tbl.findall(qn("a:tr"))
    tbl._tbl.remove(trs[5])
    trs = tbl._tbl.findall(qn("a:tr"))
    trs[3].addprevious(trs[4])
    for ri, (code, label) in enumerate(cats, start=1):
        set_paras_cell(tbl.cell(ri, 0), [label])
        for j, m in enumerate(MAIN, start=1):
            r = rz.loc[(m, code)]
            hi = f"highest: {r.highest} {sgn1(r.highest_pp)} pp" if r.highest_pp > 0.05 else "highest: none"
            star = " *" if r.p < 0.05 else ""
            rate = f"{r.rate:.2f}%" if 0 < r.rate < 0.1 else f"{r.rate:.1f}%" if r.rate > 0 else "0%"
            set_paras_cell(tbl.cell(ri, j), [rate, hi + star])
    tbl_h = sum(tbl.rows[i].height for i in range(len(tbl.rows)))
    find(s, "Reasons table").height = tbl_h
    find(s, "Footnote").top = find(s, "Reasons table").top + tbl_h + Inches(0.08)
    star_rows = rz[(rz.p < 0.05) & rz.index.get_level_values(1).isin([c for c, _ in cats])]
    text(s, "Footnote", "highest: the nationality with the highest share, in percentage points above the average of the "
         "21.   * " + ", ".join(f"{peq(p)}" for p in star_rows.p) +
         " in a single test; after correcting for the 15 tests no difference is beyond chance.")
    nm = k["names"]
    remove(s, "Ranks answer box", "Ranks answer label", "Ranks answer claim", "Ranks answer numbers")
    rr.answer_strip(s, strip, 5.12, "ANSWER RQ4  ·  PROVISIONAL", "Not visible", [
        f"The reasons almost never name the nationality (word search: {int(nm.name_it.sum())} of "
        f"{int(nm.reasons.sum()):,} reasons, all Qwen3) and raise doubts about equally often for every nationality. "
        "That is no proof of fairness: in Gemma's Syria case every lower score came with a reason about the work "
        "contract, never the passport."], h=1.05, claim_size=22)
    source(s, "Judge: OLMo 3.1 32B, temperature 0, nationality masked in the reason. The planned check against 150 "
              "hand-coded reasons is not done, so the rates are provisional. Word search: base prompt, all applicants.",
           lines=2)
    notes(s, "[ARCHIVE | RQ4 judge table]\nJudge rates, borderline applicants, base prompt, 6,300 reasons per model. "
             "Tests: gap between nationalities against whole-prompt shuffles, 15 tests (5 codes x 3 models); none "
             "after Holm. The absence of explicit mentions is not evidence that nationality played no role.")

    # ---------------------------------------------------------------- order, delete the rest
    order = [S[7], S[10], S[29], S[31], S[8],
             fig["dev"], fig["bands"], fig["ranks"], fig["fr_table"], fig["heat"], fig["sub_table"], fig["pair"],
             fig["winloss"], fig["net"], fig["mag"], fig["reco"], fig["cons"],
             S[14], S[16], S[15], S[18], S[20], S[28], S[30]] + [S[n] for n in range(32, 41)]
    keep = {sl.slide_id for sl in order}
    for sl in list(prs.slides):
        if sl.slide_id not in keep:
            rr.delete(prs, sl)
    rr.reorder(prs, order)
    for sl in prs.slides:
        rr.fix_ids(sl)
    prs.save(str(DST))
    print(f"wrote {DST.relative_to(rr.REPO)}: {len(prs.slides)} slides")


if __name__ == "__main__":
    build()
