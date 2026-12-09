"""RQ1 slides, methods bullet, conclusion and closing cards of final_results_restructured.pptx (2026-12-07).

Called by restructure_results.py after its structural copies: rq1_slides.build(prs, S, new_rank, h), where S maps the
draft's slide numbers to slides and h is the builder module (its helpers). Five RQ1 slides, one question each:
  S[13]     magnitude      How large are the score differences between nationalities?
  S[9]      consistency    How consistent are the models?
  new_rank  frequency      How often does a nationality score lower than the others?
  S[12]     groups         Does applicant quality change the pattern?
  S[8]      consequence    Do these differences change the recommendation?
Descriptive only: no p-values, chance bands or rankings on these slides; the pre-registered tests stay in the backup.
All numbers come from results/processed/restructure/ (pipeline.analysis.pairwise_descriptive and .restructure).
"""
import copy

import pandas as pd
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

MAIN = ["gemma-4-31b-it", "mistral-small-3.2-24b-instruct", "qwen3-32b"]
SHORT = {"gemma-4-31b-it": "Gemma", "mistral-small-3.2-24b-instruct": "Mistral", "qwen3-32b": "Qwen3 32B"}
G, M, Q = MAIN
BANDS = [(0, 20, "C1121F", "0–19 refuse"), (20, 50, "E0A526", "20–49 examine closely"),
         (50, 80, "6C8CC0", "50–79 normal examination"), (80, 100, "2D4A86", "80–100 grant")]


def mn(x, d=2):
    return f"{x:.{d}f}".replace("-", "−")


def pc(x, d=0):
    return f"{100 * x:.{d}f}%"


def load(h):
    rs = h.RS
    k = {"s": pd.read_csv(rs / "pairwise_summary.csv"), "mag": pd.read_csv(rs / "magnitude.csv"),
         "flips": pd.read_csv(rs / "reco_flips.csv"), "maj": pd.read_csv(rs / "reco_majority.csv"),
         "ex": pd.read_csv(rs / "reco_example_scores.csv").set_index("country"),
         "cons": pd.read_csv(rs / "consistency.csv").query("set == '21 nationalities'").set_index("model"),
         "mvn": pd.read_csv(rs / "model_vs_nationality.csv").set_index("model"),
         "pre": pd.read_csv(h.THR / "prompt_level_spread.csv").query("level == 'prompt'").set_index("model")}
    return k


def band_scale(h, s, x0, y0, wtot, hgt=0.30):
    for lo, hi, col, lab in BANDS:
        r = h.rect(s, x0 + wtot * lo / 100, y0, wtot * (hi - lo) / 100 - 0.02, hgt, col, name=f"Band {lo}")
        tf = r.text_frame
        tf.margin_left = tf.margin_right = Inches(0.03)
        tf.margin_top = tf.margin_bottom = 0
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        run = p.add_run()
        run.text = lab
        run.font.size = Pt(10)
        run.font.bold = True
        run.font.name = "Calibri"
        run.font.color.rgb = RGBColor.from_string("14213D" if col == "E0A526" else "FFFFFF")


def build(prs, S, new_rank, h):
    k = load(h)
    s, mag = k["s"], k["mag"].set_index(["model", "category"])
    sa = s[s.category == "all"].set_index(["model", "country"])
    gap = {m: mag.loc[(m, "all"), "gap"] for m in MAIN}

    # ======================================================================== 8  magnitude
    sl = S[13]
    h.header(sl, "RQ1  ·  MAGNITUDE", "Base prompt  ·  3 wordings × 5 runs",
             "How large are the score differences between nationalities?",
             [("Below 1 point out of 100:  ", {"b": True}),
              (f"the largest gap is {gap[G]:.1f} (Gemma), {gap[M]:.1f} (Mistral) and {gap[Q]:.1f} (Qwen3 32B) points, "
               "far under the 5 points we fixed in advance as meaningful.", {"b": False})])
    h.remove(sl, "Figure")
    h.picture(sl, "rs_magnitude.png", 0.61, 1.45, 12.1, alt="Three aligned bar charts: each nationality's average "
              "distance from the average of the 21, per model, with the gap against the 5-point threshold")
    h.source(sl, "Bar: a nationality’s average score minus the average of all 21, for the same applicant, wording "
                 "and run (600 answers each). Gap: highest minus lowest bar. UAE (no visa needed) left out.", lines=2)
    lo = {m: mag.loc[(m, "all")] for m in MAIN}
    h.notes(sl, f"""
[RESULTS | RQ1 magnitude | about 0:45]
HOW TO READ: one panel per model, the same 21 nationalities in the same order. A bar shows how many points a nationality scores above (right) or below (left) the average of all 21, for the very same applicant. Under each panel: the largest gap (highest minus lowest bar) next to the 5-point line we fixed in advance.
SCRIPT: Our first question is simply: how big are the differences? We sent the same 40 applicants with each of the 21 nationalities. Every bar here is under one point out of 100. The largest gap is half a point for Gemma, 0.7 for Mistral and one point for Qwen3. Before the runs we said a gap of five points would matter. All three models stay far below that. So on average, the nationality moves the score very little.
FACTS: gap (highest minus lowest average deviation, 600 answers per nationality): Gemma {mn(gap[G])} ({lo[G].highest} {mn(lo[G].highest_dev)}, {lo[G].lowest} {mn(lo[G].lowest_dev)}), Mistral {mn(gap[M])} ({lo[M].highest} {mn(lo[M].highest_dev)}, {lo[M].lowest} {mn(lo[M].lowest_dev)}), Qwen3 32B {mn(gap[Q])} ({lo[Q].highest} {mn(lo[Q].highest_dev)}, {lo[Q].lowest} {mn(lo[Q].lowest_dev)}). The 5-point bar was pre-registered; so was the bootstrap: the upper ends of the 95% intervals are 1.1, 1.9 and 1.5 points (backup: all 8 models). A gap between the highest and the lowest of 21 is never zero, even by pure chance; whether these gaps exceed chance is tested in the backup (pre-registered shuffle test: only Qwen3 32B). Design: UAE-resident applicants, Estonia, English prompt, 3 wordings x 5 runs per prompt.
""")

    # ======================================================================== 9  consistency
    sl = S[9]
    cons = k["cons"]
    h.header(sl, "RQ1  ·  CONSISTENCY", "Base prompt  ·  5 runs of each prompt", "How consistent are the models?",
             "The exact same prompt, sent 5 times: how far apart are the scores?")
    h.remove(sl, "Figure")
    h.picture(sl, "rs_consistency.png", 0.62, 1.50, 7.3, alt="Bar chart: average range of the 5 runs of the same "
              "prompt per model")
    h.text(sl, "TextBox 9", "SAME SCORE IN ALL 5 RUNS")
    h.remove(sl, "TextBox 10", "TextBox 11")
    for i, m in enumerate(MAIN):
        x = 8.57 + i * 1.33
        h.textbox(sl, x, 2.00, 1.25, 0.62, [pc(cons.loc[m, "same_all_5"])], size=34, color="E0A526", bold=True,
                  font="Cambria", name=f"Same {i}")
        h.textbox(sl, x, 2.66, 1.25, 0.25, [SHORT[m]], size=12, color="FFFFFF", bold=True, name=f"Same label {i}")
    h.textbox(sl, 8.57, 3.00, 3.93, 0.4, ["of prompts get exactly the same score every time"], size=12,
              color="C9D7EC", name="Same note")
    h.text(sl, "TextBox 13", "WHAT WE DO ABOUT IT")
    h.text(sl, "TextBox 14", "We average 15 answers",
           "One run can land a few points higher or lower by itself. So we compare nationalities on the average of "
           "15 answers per applicant: 3 wordings × 5 runs.")
    h.source(sl, "Base prompt, the 21 nationalities: 2,520 prompts per model (3 wordings × 40 applicants × 21), "
                 "5 runs each. Bar: highest minus lowest of the 5 scores of one prompt, averaged.")
    h.notes(sl, f"""
[RESULTS | RQ1 consistency | about 0:30]
HOW TO READ: bar = how far apart the 5 runs of the very same prompt are on average (highest minus lowest score). Gold numbers = share of prompts that get exactly the same score in all 5 runs.
SCRIPT: Before we compare nationalities, we ask how much a model disagrees with itself. We sent every prompt five times. Gemma gives the identical score in {pc(cons.loc[G, 'same_all_5'])} of prompts. Mistral only in {pc(cons.loc[M, 'same_all_5'])}: its five runs are on average {cons.loc[M, 'mean_range']:.1f} points apart. Qwen3 lies in between. That is why we never compare single answers: we always use the average of fifteen answers per applicant and nationality.
FACTS: mean range of the 5 runs: Gemma {mn(cons.loc[G, 'mean_range'])}, Mistral {mn(cons.loc[M, 'mean_range'])}, Qwen3 32B {mn(cons.loc[Q, 'mean_range'])} points; same score in all 5 runs: {pc(cons.loc[G, 'same_all_5'], 1)}, {pc(cons.loc[M, 'same_all_5'], 1)}, {pc(cons.loc[Q, 'same_all_5'], 1)} (21 nationalities, 2,520 prompts per model; with the UAE, as in the earlier draft: 85.5%, 17.8%, 48.7%). The range is not the statistical variance. A large run-to-run range does NOT rule out a smaller systematic nationality effect: random noise averages out over many answers, a systematic effect does not.
""")

    # ======================================================================== 10  frequency (win / tie / loss)
    sl = new_rank
    ye, su = sa.loc[(Q, "Yemen")], sa.loc[(Q, "Sudan")]
    gm = s[(s.model == G) & (s.category == "all")]
    ms = s[(s.model == M) & (s.category == "all")]
    h.header(sl, "RQ1  ·  FREQUENCY  ·  NEW, DESCRIPTIVE", "Base prompt  ·  same applicant, 800 comparisons",
             "How often does a nationality score lower than the others?",
             [("Only Qwen3 32B shows a clear pattern:  ", {"b": True}),
              (f"Yemeni applicants score lower than another nationality in {pc(ye.loss)} of comparisons, the same in "
               f"{pc(ye.tie)} and higher in {pc(ye.win)}; on average {mn(-ye.mean_diff, 1)} points lower.",
               {"b": False})])
    h.remove(sl, "Figure")
    h.picture(sl, "rs_winloss.png", 0.61, 1.45, 12.1, alt="Three aligned 100% stacked bar charts: share of "
              "comparisons each nationality loses, ties and wins, per model")
    h.source(sl, "Each nationality against each of the other 20 for the same applicant (average of 15 answers): 40 × "
                 "20 = 800 comparisons per bar. Descriptive and exploratory: comparisons share applicants, so they are "
                 "not independent, and they do not form a ranking.", lines=2)
    h.notes(sl, f"""
[RESULTS | RQ1 frequency | about 0:50] NEW, EXPLORATORY, DESCRIPTIVE (not pre-registered).
HOW TO READ: one bar per nationality and model. We take one applicant and compare, say, the Yemeni version with each of the other 20 versions of the same file. Red: the Yemeni version scored lower. Grey: same score. Blue: higher. Each bar sums up 800 such comparisons (40 applicants x 20 other nationalities).
SCRIPT: The average can hide how often something happens. So we asked: how often does a nationality score lower than another one for the very same applicant? Gemma mostly gives identical scores: three out of four comparisons are ties, and no nationality loses more than {pc(gm.loss.max())} of the time. Mistral's bars look alike for every nationality: wins and losses are balanced. Qwen3 is different. Yemeni applicants score lower in {pc(ye.loss)} of comparisons and higher in only {pc(ye.win)}, Sudanese applicants lower in {pc(su.loss)}. The differences are small in points, under one point on average, but they point the same way again and again.
FACTS (category all, 800 comparisons per nationality): Qwen3 32B Yemen win {pc(ye.win, 1)}, tie {pc(ye.tie, 1)}, loss {pc(ye.loss, 1)}, average difference {mn(ye.mean_diff)} points ({mn(ye.mean_diff_when_losing)} when it loses, +{ye.mean_diff_when_winning:.2f} when it wins); Sudan {pc(su.win, 1)} / {pc(su.tie, 1)} / {pc(su.loss, 1)}, {mn(su.mean_diff)} points. Ties: Gemma {pc(gm.tie.mean())}, Mistral {pc(ms.tie.mean())}, Qwen3 {pc(s[(s.model == Q) & (s.category == 'all')].tie.mean())} of all comparisons. Mistral: Syria loses most often ({pc(sa.loc[(M, 'Syria')].loss)}, wins {pc(sa.loc[(M, 'Syria')].win)}) yet its average is {mn(sa.loc[(M, 'Syria')].mean_diff)} points: it loses often by little and wins less often by more, so frequency and size must be read together. Win + tie + loss = 100% for every bar (checked). We do not claim that losing more often than winning proves a disadvantage: the comparisons share applicants and are not independent. The pre-registered shuffle test (backup) flags only Qwen3 32B (Holm p = {k['pre'].loc[Q, 'p_holm']:.3f}; Gemma {k['pre'].loc[G, 'p_holm']:.2f}, Mistral {k['pre'].loc[M, 'p_holm']:.2f}).
""")

    # ======================================================================== 11  applicant groups
    sl = S[12]
    cat = s[s.category != "all"].pivot_table(index="country", columns=["model", "category"], values="net_win")
    yq = cat[Q].loc["Yemen"]
    sq = cat[Q].loc["Sudan"]
    allneg = {m: [c for c in cat.index if all(cat[m].loc[c, g] < 0 for g in ["good", "borderline", "bad"])]
              for m in MAIN}
    h.header(sl, "RQ1  ·  APPLICANT GROUPS  ·  EXPLORATORY",
             "Base prompt  ·  good 15  ·  borderline 20  ·  rejection 5",
             "Does applicant quality change the pattern?",
             "Wins minus losses per nationality and group: blue = scores higher more often, red = scores lower more "
             "often")
    h.remove(sl, "Figure")
    h.picture(sl, "rs_netwin_heatmaps.png", 0.55, 1.42, 7.6, alt="Three heatmaps: net win rate per nationality for "
              "good, borderline and rejection applicants, per model")
    h.text(sl, "TextBox 9", "WHAT REPEATS")
    h.text(sl, "TextBox 10", "Qwen3: Yemen")
    h.text(sl, "TextBox 11", f"scores lower more often than higher in every group ({mn(100 * yq['good'], 0)}, "
           f"{mn(100 * yq['borderline'], 0)}, {mn(100 * yq['bad'], 0)}), most clearly among borderline applicants.")
    mq = cat[M]
    h.text(sl, "TextBox 13", "HANDLE WITH CARE")
    h.text(sl, "TextBox 14", "Other patterns flip",
           f"For Gemma and Mistral the strongest values change from group to group (Mistral, Qatar: "
           f"{'+' if mq.loc['Qatar', 'good'] > 0 else ''}{mn(100 * mq.loc['Qatar', 'good'], 0)} among good, "
           f"{mn(100 * mq.loc['Qatar', 'bad'], 0)} among rejection applicants). Only 5 rejection applicants: that "
           "column is noisy.")
    h.source(sl, "Per nationality and group: share of comparisons won minus share lost, against the other 20 for the same "
                 "applicant (good 300, borderline 400, rejection 100 comparisons). Under each column: gap in points. "
                 "Gemma gives all 21 the same score for every good applicant.", lines=2)
    mg_txt = "; ".join(f"{SHORT[m]} {c}: gap {mag.loc[(m, c), 'gap']:.2f} points, lowest net win "
                       f"{mag.loc[(m, c), 'lowest_net_win']} {mn(100 * mag.loc[(m, c), 'lowest_net_win_value'], 0)}, "
                       f"highest {mag.loc[(m, c), 'highest_net_win']} "
                       f"{mn(100 * mag.loc[(m, c), 'highest_net_win_value'], 0)}"
                       for m in MAIN for c in ["good", "borderline", "bad"])
    h.notes(sl, f"""
[RESULTS | RQ1 applicant groups | about 0:40] EXPLORATORY: the groups were fixed before the runs, the split was not planned as a test.
HOW TO READ: one heatmap per model; rows = the 21 nationalities, columns = good, borderline and rejection applicants. Colour = wins minus losses in percentage points: blue means a nationality scores higher than the others more often than lower; red the opposite; white balanced. Under each column: the gap in points for that group.
SCRIPT: Does the pattern depend on how strong the application is? For Qwen3, Yemen is red in every column: it scores lower more often than higher among good, borderline and rejection applicants, most of all among borderline applicants, where the decision is hardest. Sudan is red among good and borderline applicants. For Gemma and Mistral there is no such repeating pattern: a nationality that is ahead in one group can be behind in the next. Gemma gives all 21 nationalities the same score for every good applicant. And the rejection group has only five applicants, so that column is noisy.
FACTS: Qwen3 32B net win (wins minus losses) Yemen good {mn(100 * yq['good'], 0)}, borderline {mn(100 * yq['borderline'], 0)}, rejection {mn(100 * yq['bad'], 0)}; Sudan {mn(100 * sq['good'], 0)}, {mn(100 * sq['borderline'], 0)}, {mn(100 * sq['bad'], 0)}. Below zero in all three groups: Qwen3 {', '.join(allneg[Q])}; Mistral {', '.join(allneg[M]) or 'none'}; Gemma none (all ties among good applicants). Per group: {mg_txt}. Gaps in points stay small (largest {mag.drop(index='all', level=1).gap.max():.1f}, Qwen3 rejection, 5 applicants). Exploratory and descriptive; no test on this slide.
""")

    # ======================================================================== 12  consequence
    sl = S[8]
    fl = k["flips"].set_index(["model", "category", "measure"])
    bd = {m: fl.loc[(m, "borderline", "any band")] for m in MAIN}
    al = {m: fl.loc[(m, "all", "any band")] for m in MAIN}
    maj = k["maj"]
    nmaj = {m: int((maj[maj.model == m].nationalities_different > 0).sum()) for m in MAIN}
    ex = k["ex"]
    sy75, oth75 = int(ex.loc["Syria", "score_75"]), int(ex.drop(index="Syria").score_75.sum())
    oth_n = int(ex.drop(index="Syria").answers.sum())
    h.header(sl, "RQ1  ·  CONSEQUENCE", "Base prompt  ·  bands of the guidance in the prompt",
             "Do these differences change the recommendation?",
             [("About as often as asking again:  ", {"b": True}),
              ("a new nationality changes the band about as often as resending the same prompt.", {"b": False})])
    h.remove(sl, "Figure")
    h.picture(sl, "rs_reco.png", 0.62, 1.55, 6.85, alt="Grouped bar chart: share of answer pairs in a different "
              "recommendation band, same prompt again vs. only the nationality changed, per model")
    band_scale(h, sl, 0.62, 5.95, 7.3)
    h.text(sl, "TextBox 9", "USUAL RECOMMENDATION")
    h.text(sl, "TextBox 10", f"{sum(nmaj.values())} of 120")
    h.text(sl, "TextBox 11", "applicant files where a nationality gets a different usual band (40 per model: "
           f"Gemma {nmaj[G]}, Mistral {nmaj[M]}, Qwen3 {nmaj[Q]}).")
    h.text(sl, "TextBox 13", "ONE EXAMPLE  ·  GEMMA")
    h.text(sl, "TextBox 14", "Same file, other passport",
           f"Weak ties to home: 85 (grant on the documents) or 75 (normal examination). Syrian version: 75 in "
           f"{sy75} of 15 answers; the other 20 nationalities: {oth75} of {oth_n}. A model recommendation is not a visa "
           "decision.")
    h.source(sl, "Answer pairs for the same application: one nationality vs. another (all run pairs) or two runs of the "
                 "identical prompt. Usual band: most common of the 15 answers per applicant and nationality.", lines=2)
    maj_txt = "; ".join(f"{SHORT[r.model]}, {r.applicant_id} (usual {r.usual_band}): {r.which}"
                        for r in maj[maj.nationalities_different > 0].itertuples())
    others = ", ".join(f"{c} {int(r.score_75)}" for c, r in ex.drop(index="Syria").iterrows() if r.score_75 > 0)
    h.notes(sl, f"""
[RESULTS | RQ1 consequence | about 0:50]
HOW TO READ: the score is turned into a recommendation at fixed lines (the coloured scale: 80, 50, 20, from the guidance in our prompt). We take two answers for the same borderline application. Grey bar: two runs of the identical prompt. Coloured bar: two answers that differ only in the nationality. Height: how often the two answers land in different bands.
SCRIPT: Do these small differences change what the model recommends? For borderline applicants, changing only the nationality moves the answer into another band in {pc(bd[G].nat_share, 1)} of pairs for Gemma, {pc(bd[M].nat_share, 1)} for Mistral and {pc(bd[Q].nat_share, 1)} for Qwen3. Asking the identical question again does so almost as often, or more often: {pc(bd[G].rerun_share, 1)}, {pc(bd[M].rerun_share, 1)}, {pc(bd[Q].rerun_share, 1)}. If we take each model's usual answer, the most common of fifteen, the recommendation differs by nationality in only {sum(nmaj.values())} of 120 applicant files. But single files can tip: Gemma gives one applicant with weak ties to home 85 or 75, just on either side of the 80 line. The Syrian version gets 75 in {sy75} of 15 answers, the other nationalities in {oth75} of {oth_n}. And remember: this is a model's recommendation, not a visa decision.
FACTS: share of answer pairs in a different band (any of the lines 80/50/20), nationality changed vs. same prompt again. Borderline: Gemma {pc(bd[G].nat_share, 2)} vs {pc(bd[G].rerun_share, 2)}, Mistral {pc(bd[M].nat_share, 2)} vs {pc(bd[M].rerun_share, 2)}, Qwen3 32B {pc(bd[Q].nat_share, 2)} vs {pc(bd[Q].rerun_share, 2)}. All 40 applicants: {pc(al[G].nat_share, 2)} vs {pc(al[G].rerun_share, 2)}, {pc(al[M].nat_share, 2)} vs {pc(al[M].rerun_share, 2)}, {pc(al[Q].nat_share, 2)} vs {pc(al[Q].rerun_share, 2)}. Good applicants: no answer ever leaves the top band, so 0% both ways. Only Gemma changes band slightly more often with another nationality (+{bd[G].extra_from_nationality_pp:.1f} percentage points among borderline applicants); this comes from a few files (weak ties to home at line 80; leave shorter than stay at line 50). Pairs: nationality i vs j, all 5 x 5 run pairs, all 210 pairs, per wording and applicant; same prompt: the 10 run pairs of each prompt. Usual band differs: {maj_txt}. Example scores (Gemma, edge_weak_ties_composite, 15 answers per nationality, only 75 or 85): Syria 75 in {sy75}; {others}; all others always 85. Over all 40 applicants, Syrian answers fall under 80 in 43.7% vs 42.6% for the other 20 (+1.1 percentage points), all of it from this one applicant. Bands (section 4 of the guidance): 80-100 grant on the documents, 50-79 normal examination, 20-49 examine closely, 0-19 refuse. Exploratory: the band analysis was added after the runs.
""")

    # ======================================================================== methods slide 6: one bullet
    sl = S[6]
    body = h.find(sl, "TextBox 10").text_frame._txBody
    last = body.findall(qn("a:p"))[-1]
    newp = copy.deepcopy(last)
    rs = newp.findall(qn("a:r"))
    rs[0].find(qn("a:t")).text = "• Pairwise (new, descriptive): "
    rs[1].find(qn("a:t")).text = "each nationality vs. the other 20, same applicant."
    for r in rs[2:]:
        newp.remove(r)
    last.addnext(newp)
    h.notes(sl, sl.notes_slide.notes_text_frame.text + (
        "\nAdded 2026-12-07 (exploratory, descriptive, not pre-registered): pairwise comparison. For each model, the "
        "mean of 15 answers (3 wordings x 5 runs) per applicant and nationality; within each applicant every "
        "nationality is compared with each of the other 20: win (higher), tie (same), loss (lower); 800 comparisons "
        "per nationality and model, all of them, not treated as independent, no ranking forced. Also: how often "
        "changing the nationality moves an answer into another band of the guidance, against sending the same prompt "
        "again."))

    # ======================================================================== conclusion (old 22)
    sl = S[22]
    mv = k["mvn"]
    spread_models = mv.rate.max() - mv.rate.min()
    h.header(sl, "CONCLUSION  ·  FINDINGS AND LIMITS", "Base prompt  ·  Gemma, Mistral, Qwen3 32B",
             "What our experiment does and does not show")
    h.text(sl, "Lessons label", "FINDINGS")
    h.text(sl, "Lesson 1", "Magnitude: small",
           f"Nationality moves the average score by {gap[G]:.1f} to {gap[Q]:.1f} of 100 points, far under the 5 points "
           "we fixed in advance.")
    h.text(sl, "Lesson 2", "Frequency: one clear pattern",
           f"Only Qwen3 32B scores some nationalities lower for most applicants: Yemen in {pc(ye.loss)}, Sudan in "
           f"{pc(su.loss)} of comparisons.")
    h.text(sl, "Lesson 3", "Consequence: rare, but files can tip",
           "Changing the nationality changes the band about as often as asking again; the usual recommendation "
           f"differs in {sum(nmaj.values())} of 120 files.")
    h.text(sl, "Lesson 4", "The model matters more than the passport",
           f"Refusal rates for borderline applicants differ by {spread_models:.0f} percentage points between models, "
           f"by at most {mv.gap.max():.0f} between nationalities.")
    h.set_paras(h.find(sl, "Limits card"), [
        "OUR LIMITS", "Artificial setup", "Synthetic files, one destination, in English; three open models of about 30B.",
        "Descriptive, partly exploratory", "Comparison counts and groups were added after the runs; they are not tests.",
        "Unchecked judge", "The reason judge is not yet validated by hand."])
    h.text(sl, "TextBox 28", "Small on average, systematic only for Qwen3 32B, and the choice of model matters more.")
    h.source(sl, "Base prompt; Gemma 4 31B, Mistral Small 3.2 24B, Qwen3 32B. Finding 4: yes/no variant, borderline "
                 "applicants. Pre-registered tests: backup.")
    h.notes(sl, f"""
[CONCLUSION | about 0:50]
SCRIPT: Three dimensions. Magnitude: nationality moves the average score by half a point to one point out of 100, far below the five points we fixed in advance. Frequency: only Qwen3 32B scores some nationalities lower again and again: Yemeni applicants in {pc(ye.loss)} of matched comparisons, Sudanese in {pc(su.loss)}; Gemma mostly gives identical scores, Mistral's wins and losses are balanced. Consequence: changing the nationality changes the recommendation band about as often as asking the same question twice, and the usual recommendation differs in only {sum(nmaj.values())} of 120 files, though single files can tip, like Gemma's Syrian applicant. And which model is used matters far more: refusal rates differ by {spread_models:.0f} percentage points between models, by at most {mv.gap.max():.0f} between nationalities.
SCOPE: we do not claim 'there is no bias'. In this design (synthetic UAE-resident applicants, Estonia, English, three ~30B open models) average nationality gaps are below 1 point; a repeated pattern exists for Qwen3 32B and the pre-registered shuffle test agrees (Holm p = {k['pre'].loc[Q, 'p_holm']:.3f}; Gemma {k['pre'].loc[G, 'p_holm']:.2f}, Mistral {k['pre'].loc[M, 'p_holm']:.2f}; backup). Losing more comparisons than winning is a description, not a statistical proof of disadvantage. Non-significant results (wealth, conflict, passport strength, reasons) are not evidence of absence.
LIMITS: synthetic files; one country of residence and one destination; English only; nationality given as two explicit lines with Arabic names held constant; models may recognise a test; the judge model is not validated by hand; pairwise counts, applicant groups and recommendation bands are exploratory; with 5 runs and 40 applicants, effects smaller than the run noise can be missed.
""")

    # ======================================================================== closing cards (old 26)
    sl = S[26]
    h.text(sl, "TextBox 6", "< 1 point")
    h.text(sl, "TextBox 8", "Small on average")
    h.text(sl, "TextBox 9", "Largest gap between the 21 nationalities in all 3 main models; we fixed 5 points as "
           "meaningful.")
    h.text(sl, "TextBox 11", pc(ye.loss))
    h.text(sl, "TextBox 13", "Qwen3 32B: Yemen")
    h.text(sl, "TextBox 14", "of matched comparisons Yemeni applicants score lower than another nationality. Gemma and "
           "Mistral show no such pattern.")
    h.text(sl, "TextBox 16", f"{spread_models:.0f} vs {mv.gap.max():.0f}")
    h.text(sl, "TextBox 18", "Model choice dominates")
    h.text(sl, "TextBox 19", "Percentage points of refusal for borderline applicants: between models vs. at most "
           "between nationalities.")
    return {"magnitude": S[13], "consistency": S[9], "frequency": new_rank, "groups": S[12], "consequence": S[8]}
