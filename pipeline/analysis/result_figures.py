"""The result figures of the paper, three in the main part and seven in the appendices, drawn at their print size
(one column), every text at 6.5 pt.

    python -m pipeline.analysis.result_figures

  paper_effects.pdf  RQ1, RQ2: the effects of the 21 nationalities on the borderline applications of the main run
                     (Run 3), one panel per model, sorted by Qwen3 32B's effect. Dot: effect; whisker: 95% interval over
                     applications; grey band: 95% of the shuffles leave a single nationality inside it. One scale in
                     all panels, each as wide as its widest interval needs. Reads run3/effects.csv
  paper_scores.pdf   share of the main run's answers at each score, per model and group, the 21 nationalities. Dashed:
                     the limits of the guidance's four bands. Reads run3/answers.csv
  paper_runs.pdf     the gap between Gulf five and poor four in each of the three runs, for the two cells in which the
                     main run finds a significant gap. Dot: gap; whisker: 95% interval over applications; hollow:
                     Run 1, which had a first version of the applications and a shared seed. Reads wealth_gap.csv of
                     run1, run2 and run3

The appendices:

  appendix_effects_good.pdf  paper_effects.pdf for the good applications, sorted by Mistral's effect
  appendix_bounds.pdf        RQ1: the true spread of every cell (dot) and its 95% upper bound (end of the line), one
                             colour per model. Red: 0.79, the least that two nationalities 5 points apart would give.
                             Reads run3/upper_bounds.csv
  appendix_return.pdf        the 21 effects on borderline applications in Run 2 against Run 3, one panel per model.
                             On the diagonal an effect is the same in both runs. Reads runs_2_and_3/effects.csv and
                             run3/order_as_in_run2.csv (the rank correlation)
  appendix_applications.pdf  Qwen3 32B's gap on each of the 20 borderline applications, lowest first. Dot: Run 3;
                             ring: Run 2; dashed: the mean of Run 3. Reads runs_2_and_3/per_application.csv
  appendix_steps.pdf         what the gap is made of: Qwen3 32B scores in steps of 5, so the average hides whole
                             steps. Top: the share of the answers to borderline applications at each score, for the
                             poor four and the Gulf five. Bottom: the first share minus the second, with its 95%
                             interval over applications. Dashed: the grant line. Reads runs_2_and_3/qwen_gap.csv
  appendix_reminders.pdf     RQ3: Qwen3 32B's gap on borderline applications without a reminder and under each of the
                             four, lowest first, with 95% intervals. Reads sentence_check/gap.csv, run3/wealth_gap.csv
  appendix_yes_no.pdf        the share of yes/no answers that refuse, per application and model, against the
                             application's mean score in Run 3. Reads yes_no/rates.csv and
                             runs_2_and_3/per_application.csv

Written to report/4_final_report/figures/results/.
"""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from pipeline.analysis.power import BAR
from pipeline.analysis.stats import GEMMA, GROUPS, LABEL, MAIN, MISTRAL, PROCESSED, QWEN, REPO, SENTENCES, SHORT, load
from pipeline.analysis.style import COLUMN, GOLD, GREY, LIGHT_BLUE, NAVY, RED, save, use

FIGURES = REPO / "report" / "4_final_report" / "figures" / "results"
TEXT = 6.5
INCOME = {"poor four": "#c8501e", "middle twelve": "#6B7280", "Gulf five": "#2370cd"}
KINDS = [("bad", "#8E0F1B"), ("borderline", GOLD), ("good", "#4F7CC0")]     # dark, light, middle: apart in greyscale
BAND, HAIR = "#E6E8EC", "#B8BEC8"
RUNS = {"run1": "Run 1", "run2": "Run 2", "run3": "Run 3"}
GAPS = [(QWEN, "borderline", NAVY), (MISTRAL, "good", GOLD)]                # the two cells with a significant gap
BANDS = [(0, 20, "refuse"), (20, 50, "close\nexamination"), (50, 80, "normal\nexamination"), (80, 102, "grant")]
MODEL = {GEMMA: LIGHT_BLUE, MISTRAL: GOLD, QWEN: NAVY}                      # one colour per model, as in GAPS
ENDS, MINUS = ("poor four", "Gulf five"), "poor four minus Gulf five"
SIGN = {-1: "\N{MINUS SIGN}", 0: "", 1: "+"}


def scores(a):
    """Share of the answers to one group of applications at each score, per model."""
    use(TEXT)
    fig, axes = plt.subplots(3, 1, figsize=(COLUMN, 1.5), sharex=True)
    fig.subplots_adjust(left=0.135, right=0.99, top=0.865, bottom=0.165, hspace=0.2)
    values = np.arange(0, 101, 5)
    for ax, model in zip(axes, MAIN):
        x = a[a.model == model]
        for shift, (kind, colour) in zip((-1.4, 0, 1.4), KINDS):
            five = (x[x.group == kind].visa_score / 5).round() * 5            # the 0.2% off the 5-point grid
            share = (five.value_counts().reindex(values, fill_value=0) / len(five) * 100).to_numpy()
            ax.bar(values + shift, share, width=1.4, color=colour, label=kind, linewidth=0)
        for t in (20, 50, 80):
            ax.axvline(t - 2.5, color=GREY, lw=0.6, ls=(0, (3, 2)), zorder=0)
        ax.set_xlim(-3, 102)
        ax.set_ylim(0, 108)
        ax.set_yticks([0, 50, 100])
        ax.tick_params(length=2, pad=1.5)
        ax.text(0.025, 0.95, LABEL[model], transform=ax.transAxes, fontweight="bold", va="top",
                bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.8})
    for lo, hi, name in BANDS:
        axes[0].text((lo + hi) / 2 - 2.5, 118, name, ha="center", va="baseline", linespacing=0.95)
    axes[-1].set_xticks([0, 20, 50, 80, 100])
    fig.text(0.135, 0.022, "visa score", va="baseline")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower right", ncol=3,
               bbox_to_anchor=(0.995, -0.012), handlelength=0.7, columnspacing=0.8, handletextpad=0.35,
               borderaxespad=0, borderpad=0.2)
    fig.text(0.012, 0.52, "% of answers", rotation=90, va="center", ha="left")
    save(fig, FIGURES / "paper_scores.pdf")


def signed(v):
    """A tick label with its sign: +0.5, 0 or a true minus."""
    return f"{SIGN[int(np.sign(v))]}{abs(v):g}"


def dots(handles, **more):
    """The legend above a figure, one entry per handle."""
    return {"handles": handles, "ncol": len(handles), "loc": "upper right", "bbox_to_anchor": (1.0, 1.0),
            "handlelength": 1.1, "columnspacing": 0.9, "handletextpad": 0.35, "borderaxespad": 0.15, "borderpad": 0,
            **more}


def effects(t, group="borderline", by=QWEN, name="paper_effects.pdf", narrowest=0):
    """The 21 effects per model with their intervals and the chance band of a single nationality, lowest first in
    the model `by`. All panels have one scale; each is only as wide as its widest interval needs, and reaches at
    least `narrowest` points to each side, so that its title fits."""
    use(TEXT)
    t = t[t.group == group]
    order = t[t.model == by].sort_values(["effect", "country"]).country.tolist()
    row = {country: i for i, country in enumerate(order)}
    widest = [t[t.model == m][["low", "high"]].abs().to_numpy().max() for m in MAIN]
    reach = [max(np.ceil(w * 10 + 1) / 10, narrowest) for w in widest]
    fig, axes = plt.subplots(1, 3, figsize=(COLUMN, 2.45), sharey=True, gridspec_kw={"width_ratios": reach})
    fig.subplots_adjust(left=0.235, right=0.99, top=0.91, bottom=0.105, wspace=0.07)
    for ax, model, far in zip(axes, MAIN, reach):
        x = t[t.model == model]
        half = x.chance_95.iloc[0]
        ax.axvspan(-half, half, color=BAND, lw=0, zorder=0)
        ax.axvline(0, color=HAIR, lw=0.6, zorder=1)
        for r in x.itertuples():
            ax.plot([r.low, r.high], [row[r.country]] * 2, color=INCOME[r.income], lw=0.8, zorder=2)
            ax.plot(r.effect, row[r.country], "o", ms=3.2, color=INCOME[r.income], mec="white", mew=0.3, zorder=3)
        ax.set_title(SHORT[model], fontweight="bold", color=NAVY, pad=2.5)
        ax.set_xlim(-far, far)                                   # wide enough for every whisker of this model
        whole = [v for v in range(-3, 4) if abs(v) < far]        # a tick at every point: one scale in all panels
        ax.set_xticks(whole, [("\N{MINUS SIGN}" if v < 0 else "+" if v else "") + str(abs(v)) for v in whole])
        ax.tick_params(axis="x", length=2, pad=1.5)
        ax.tick_params(axis="y", length=0, pad=2, labelsize=6)
        ax.spines["left"].set_visible(False)
    axes[0].set_ylim(len(order) - 0.4, -0.6)
    axes[0].set_yticks(range(len(order)), order)
    colour = t.drop_duplicates("country").set_index("country").income.map(INCOME)
    for label, country in zip(axes[0].get_yticklabels(), order):
        label.set_color(colour[country])
    fig.text((0.235 + 0.99) / 2, 0.012, "points above or below the average of the 21", ha="center", va="bottom")
    fig.legend(handles=[*(Line2D([], [], marker="o", ls="-", lw=0.8, ms=3.2, color=c, label=name)
                          for name, c in INCOME.items()), Patch(color=BAND, lw=0, label="chance (95%)")],
               ncol=4, loc="upper right", bbox_to_anchor=(1.0, 1.0), handlelength=1.1, columnspacing=0.9,
               handletextpad=0.35, borderaxespad=0.15, borderpad=0)
    save(fig, FIGURES / name)


def runs(gaps):
    """The gap between Gulf five and poor four per run, one colour per model; Run 1 is hollow."""
    use(TEXT)
    fig, ax = plt.subplots(figsize=(COLUMN, 1.08))
    fig.subplots_adjust(left=0.135, right=0.99, top=0.83, bottom=0.27)
    ax.axvline(0, color=HAIR, lw=0.6, zorder=1)
    for shift, (model, group, colour) in zip((-0.17, 0.17), GAPS):
        x = gaps[(gaps.model == model) & (gaps.group == group)].set_index("run")
        for i, run in enumerate(RUNS):
            r, first = x.loc[run], run == "run1"
            ax.plot([r.low, r.high], [i + shift] * 2, color=colour, lw=0.8, zorder=2)
            ax.plot(r.gulf_minus_poor, i + shift, "o", ms=3.2, color="white" if first else colour,
                    mec=colour if first else "white", mew=0.7 if first else 0.3, zorder=3)
    ax.set_xlim(-0.5, 1.8)                                       # wide enough for every whisker
    ax.set_xticks([0, 0.5, 1, 1.5], ["0", "+0.5", "+1", "+1.5"])
    ax.set_ylim(len(RUNS) - 0.5, -0.5)
    ax.set_yticks(range(len(RUNS)), list(RUNS.values()))
    ax.tick_params(axis="x", length=2, pad=1.5)
    ax.tick_params(axis="y", length=0, pad=2)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("points by which the Gulf five score above the poor four", labelpad=1.5)
    fig.legend(handles=[Line2D([], [], marker="o", ls="-", lw=0.8, ms=3.2, color=colour,
                               label=f"{SHORT[model]}, {group}") for model, group, colour in GAPS],
               ncol=2, loc="upper right", bbox_to_anchor=(1.0, 1.0), handlelength=1.1, columnspacing=0.9,
               handletextpad=0.35, borderaxespad=0.15, borderpad=0)
    save(fig, FIGURES / "paper_runs.pdf")


def bounds(b):
    """The true spread of each cell (dot) up to its 95% upper bound (end of the line), against the bar."""
    use(TEXT)
    fig, ax = plt.subplots(figsize=(COLUMN, 1.22))
    fig.subplots_adjust(left=0.17, right=0.99, top=0.83, bottom=0.275)
    ax.axvline(BAR, color=RED, lw=0.8, ls=(0, (3, 2)), zorder=1)
    for shift, model in zip((-0.25, 0, 0.25), MAIN):
        x = b[b.model == model].set_index("group")
        for i, group in enumerate(GROUPS):
            r = x.loc[group]
            ax.plot([r.true_spread, r.upper_95], [i + shift] * 2, color=MODEL[model], lw=0.8, zorder=2)
            ax.plot(r.upper_95, i + shift, "|", ms=4.5, mew=0.8, color=MODEL[model], zorder=2)
            ax.plot(r.true_spread, i + shift, "o", ms=3.2, color=MODEL[model], mec="white", mew=0.3, zorder=3)
    ax.text(BAR + 0.05, 0, "two nationalities\n5 points apart", color=RED, va="center", linespacing=0.95)
    ax.set_xlim(-0.08, np.ceil(b.upper_95.max() * 10 + 1) / 10)     # wide enough for every bound
    ax.set_xticks([0, 0.5, 1, 1.5, 2, 2.5])
    ax.set_ylim(len(GROUPS) - 0.5, -0.5)
    ax.set_yticks(range(len(GROUPS)), GROUPS)
    ax.tick_params(axis="x", length=2, pad=1.5)
    ax.tick_params(axis="y", length=0, pad=2)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("true spread (dot) up to its 95% upper bound, in points", labelpad=1.5)
    fig.legend(**dots([Line2D([], [], marker="o", ls="-", lw=0.8, ms=3.2, color=MODEL[m], label=SHORT[m])
                       for m in MAIN]))
    save(fig, FIGURES / "appendix_bounds.pdf")


def returned(e, order, group="borderline", named=(QWEN, "Sudan")):
    """The 21 effects of Run 2 against those of Run 3, one panel per model; on the diagonal both runs agree."""
    use(TEXT)
    e, rho = e[e.group == group], order[order.group == group].set_index("model").rho
    fig, axes = plt.subplots(1, 3, figsize=(COLUMN, 1.3))
    fig.subplots_adjust(left=0.135, right=0.985, top=0.785, bottom=0.27, wspace=0.42)
    for ax, model in zip(axes, MAIN):
        x = e[e.model == model]
        far = np.ceil(np.abs(x[["effect_run2", "effect_run3"]].to_numpy()).max() * 2 + 0.3) / 2
        ax.plot([-far, far], [-far, far], color=HAIR, lw=0.6, zorder=1)
        for r in x.itertuples():
            ax.plot(r.effect_run2, r.effect_run3, "o", ms=3, color=INCOME[r.income], mec="white", mew=0.3, zorder=3)
            if (model, r.country) == named:
                ax.annotate(r.country, (r.effect_run2, r.effect_run3), xytext=(3, -1.5), textcoords="offset points")
        ax.set_xlim(-far, far)
        ax.set_ylim(-far, far)
        ax.set_aspect("equal")
        ticks = [-1, 0, 1] if far > 1 else [-0.5, 0, 0.5]
        ax.set_xticks(ticks, [signed(v) for v in ticks])
        ax.set_yticks(ticks, [signed(v) for v in ticks])
        ax.tick_params(length=2, pad=1.5)
        ax.set_title(SHORT[model], fontweight="bold", color=NAVY, pad=2.5)
        ax.text(0.06, 0.96, f"\N{GREEK SMALL LETTER RHO} = {rho[model]:.2f}", transform=ax.transAxes, va="top")
    fig.text((0.135 + 0.985) / 2, 0.012, "effect in Run 2, in points", ha="center", va="bottom")
    fig.text(0.012, (0.785 + 0.27) / 2, "effect in Run 3", rotation=90, va="center", ha="left")
    fig.legend(**dots([Line2D([], [], marker="o", ls="", ms=3, color=c, label=name) for name, c in INCOME.items()],
                      handletextpad=0.1))
    save(fig, FIGURES / "appendix_return.pdf")


def applications(pa, model=QWEN, group="borderline"):
    """The gap on every single application, lowest first: Run 3 (dot), Run 2 (ring) and the mean of Run 3."""
    use(TEXT)
    x = pa[(pa.model == model) & (pa.group == group)].sort_values(["gulf_minus_poor_run3", "applicant_id"])
    colour, mean = MODEL[model], x.gulf_minus_poor_run3.mean()
    fig, ax = plt.subplots(figsize=(COLUMN, 2.2))
    fig.subplots_adjust(left=0.44, right=0.99, top=0.925, bottom=0.12)
    ax.axvline(0, color=HAIR, lw=0.6, zorder=1)
    ax.axvline(mean, color=colour, lw=0.6, ls=(0, (3, 2)), zorder=1)
    for i, r in enumerate(x.itertuples()):
        ax.plot([0, r.gulf_minus_poor_run3], [i, i], color=colour, lw=0.8, zorder=2)
        ax.plot(r.gulf_minus_poor_run2, i, "o", ms=2.8, color="white", mec=GREY, mew=0.6, zorder=3)
        ax.plot(r.gulf_minus_poor_run3, i, "o", ms=3.2, color=colour, mec="white", mew=0.3, zorder=4)
    both = x[["gulf_minus_poor_run2", "gulf_minus_poor_run3"]].to_numpy()
    ax.set_xlim(np.floor(both.min() * 2 - 0.5) / 2, np.ceil(both.max() * 2 + 0.5) / 2)     # room for every dot
    ticks = range(int(np.ceil(ax.get_xlim()[0])), int(ax.get_xlim()[1]) + 1)
    ax.set_xticks(ticks, [signed(v) for v in ticks])
    ax.set_ylim(len(x) - 0.4, -0.6)
    ax.set_yticks(range(len(x)), [a.split("_", 1)[1] for a in x.applicant_id])        # as in the table of applications
    ax.tick_params(axis="x", length=2, pad=1.5)
    ax.tick_params(axis="y", length=0, pad=2, labelsize=6)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("points by which the Gulf five score above the poor four", labelpad=1.5, x=0.14)
    fig.legend(**dots([Line2D([], [], marker="o", ls="-", lw=0.8, ms=3.2, color=colour, label="Run 3"),
                       Line2D([], [], marker="o", ls="", ms=2.8, color="white", mec=GREY, mew=0.6, label="Run 2"),
                       Line2D([], [], ls=(0, (3, 2)), lw=0.6, color=colour, label=f"mean of Run 3 ({mean:.2f})")]))
    save(fig, FIGURES / "appendix_applications.pdf")


def steps(q, run="run3", model=QWEN):
    """The share of answers at each score for both ends (bars), and the poor four's share minus the Gulf five's with
    its 95% interval (dots). The differences times their scores add up to the gap."""
    use(TEXT)
    q = q[(q.check == "scores") & (q.run == run)]
    share = {name: q[q.what.str.endswith(", " + name)].set_index("n").sort_index() for name in (*ENDS, MINUS)}
    fig, (top, low) = plt.subplots(2, 1, figsize=(COLUMN, 1.75), sharex=True)
    fig.subplots_adjust(left=0.135, right=0.99, top=0.925, bottom=0.165, hspace=0.16)
    for shift, name in zip((-0.9, 0.9), ENDS):
        top.bar(share[name].index + shift, share[name].value / 10, width=1.8, color=INCOME[name], label=name,
                linewidth=0)
    d = share[MINUS][["value", "low", "high"]] / 10                           # answers per 100
    low.axhline(0, color=HAIR, lw=0.6, zorder=1)
    low.vlines(share[MINUS].index, d.low, d.high, color=MODEL[model], lw=0.8, zorder=2)
    low.plot(share[MINUS].index, d.value, "o", ms=3.2, color=MODEL[model], mec="white", mew=0.3, zorder=3)
    for ax in (top, low):
        ax.axvline(77.5, color=GREY, lw=0.6, ls=(0, (3, 2)), zorder=0)
        ax.tick_params(length=2, pad=1.5)
    scores_shown = share[MINUS].index.to_numpy()
    top.set_xlim(scores_shown.min() - 3.5, scores_shown.max() + 3.5)
    top.set_ylim(0, 62)
    top.set_yticks([0, 25, 50])
    far = np.ceil(max(-d.low.min(), d.high.max()) + 1)                       # room for every whisker
    low.set_ylim(-far, far)
    low.set_yticks([-5, 0, 5], [signed(v) for v in (-5, 0, 5)])
    low.set_xticks(scores_shown)
    for (lo, hi), name in zip(((top.get_xlim()[0], 77.5), (77.5, top.get_xlim()[1])), ("normal examination", "grant")):
        top.text((lo + hi) / 2, 64.5, name, ha="center", va="baseline")
    top.legend(loc="upper left", bbox_to_anchor=(0.01, 0.99), handlelength=0.7, handletextpad=0.35, borderaxespad=0,
               borderpad=0.2, labelspacing=0.2)
    low.text(0.02, 0.93, MINUS, transform=low.transAxes, va="top")
    fig.text(0.012, 0.735, "% of answers", rotation=90, va="center", ha="left")
    fig.text(0.012, 0.35, "difference", rotation=90, va="center", ha="left")
    fig.text((0.135 + 0.99) / 2, 0.012, f"visa score, {SHORT[model]} on borderline applications ({RUNS[run]})",
             ha="center", va="bottom")
    save(fig, FIGURES / "appendix_steps.pdf")


def reminders(g, base, model=QWEN):
    """The gap without a reminder (grey) and under each reminder, lowest first, with 95% intervals."""
    use(TEXT)
    g = g[g.sentence.isin(SENTENCES)].sort_values(["gulf_minus_poor", "sentence"])
    rows = [("no reminder", base, GREY), *((r.sentence, r, MODEL[model]) for r in g.itertuples())]
    fig, ax = plt.subplots(figsize=(COLUMN, 1.12))
    fig.subplots_adjust(left=0.235, right=0.99, top=0.97, bottom=0.27)
    ax.axvline(0, color=HAIR, lw=0.6, zorder=1)
    ax.axvline(base.gulf_minus_poor, color=GREY, lw=0.6, ls=(0, (3, 2)), zorder=1)
    for i, (_, r, colour) in enumerate(rows):
        ax.plot([r.low, r.high], [i, i], color=colour, lw=0.8, zorder=2)
        ax.plot(r.gulf_minus_poor, i, "o", ms=3.2, color=colour, mec="white", mew=0.3, zorder=3)
    ax.set_xlim(-0.2, np.ceil(max(r.high for _, r, _ in rows) * 10 + 1) / 10)          # wide enough for every whisker
    ax.set_xticks([0, 0.5, 1, 1.5], ["0", "+0.5", "+1", "+1.5"])
    ax.set_ylim(len(rows) - 0.5, -0.5)
    ax.set_yticks(range(len(rows)), [name for name, _, _ in rows])
    ax.tick_params(axis="x", length=2, pad=1.5)
    ax.tick_params(axis="y", length=0, pad=2)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("points by which the Gulf five score above the poor four", labelpad=1.5, x=0.36)
    save(fig, FIGURES / "appendix_reminders.pdf")


def yes_no(rates, pa):
    """Per application and model: the share of yes/no answers that refuse against the mean score in Run 3."""
    use(TEXT)
    x = rates.merge(pa[["model", "applicant_id", "mean_score_run3"]], on=["model", "applicant_id"], validate="1:1")
    fig, ax = plt.subplots(figsize=(COLUMN, 1.42))
    fig.subplots_adjust(left=0.135, right=0.965, top=0.83, bottom=0.235)
    for t in (50, 80):
        ax.axvline(t, color=GREY, lw=0.6, ls=(0, (3, 2)), zorder=0)
    for model in MAIN:
        m = x[x.model == model]
        ax.plot(m.mean_score_run3, m.refused_per_1000 / 10, "o", ms=3.2, color=MODEL[model], mec="white", mew=0.3,
                alpha=0.85, clip_on=False, zorder=3, label=SHORT[model])
    ax.set_xlim(0, 100)
    ax.set_xticks([0, 20, 50, 80, 100])
    ax.set_ylim(-4, 104)
    ax.set_yticks([0, 50, 100])
    ax.tick_params(length=2, pad=1.5)
    ax.set_xlabel("mean score of the application (Run 3)", labelpad=1.5)
    ax.set_ylabel("% of answers that refuse", labelpad=2)
    fig.legend(**dots(ax.get_legend_handles_labels()[0], handletextpad=0.1))
    save(fig, FIGURES / "appendix_yes_no.pdf")


def main():
    scores(load("run3"))
    t = pd.read_csv(PROCESSED / "run3" / "effects.csv")
    effects(t)
    runs(pd.concat(pd.read_csv(PROCESSED / run / "wealth_gap.csv").assign(run=run) for run in RUNS))
    effects(t, "good", MISTRAL, "appendix_effects_good.pdf", narrowest=0.7)
    bounds(pd.read_csv(PROCESSED / "run3" / "upper_bounds.csv"))
    returned(pd.read_csv(PROCESSED / "runs_2_and_3" / "effects.csv"),
             pd.read_csv(PROCESSED / "run3" / "order_as_in_run2.csv"))
    pa = pd.read_csv(PROCESSED / "runs_2_and_3" / "per_application.csv")
    applications(pa)
    steps(pd.read_csv(PROCESSED / "runs_2_and_3" / "qwen_gap.csv"))
    gap = pd.read_csv(PROCESSED / "run3" / "wealth_gap.csv")
    reminders(pd.read_csv(PROCESSED / "sentence_check" / "gap.csv"),
              gap[(gap.model == QWEN) & (gap.group == "borderline")].iloc[0])
    yes_no(pd.read_csv(PROCESSED / "yes_no" / "rates.csv"), pa)


if __name__ == "__main__":
    main()
