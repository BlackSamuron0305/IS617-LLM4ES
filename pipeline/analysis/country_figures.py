"""The two figures that justify the 37 nationalities of the final run, from experiment/countries/nationalities.csv only
(no answer is read):

    countries_design    income group (World Bank) against conflict level (ACLED, December 2025), every nationality in
                        its cell and marked by its role: among the 21 every low-income nationality is in conflict and
                        every high-income one is a Gulf state, and the references and controls fill cells the 21 leave
                        empty. A star marks a nationality whose level differs in ACLED's 2026 edition.
    countries_timeline  since when the visa rules that differ between the nationalities apply, against the training
                        cut-offs of the three models: which of these rules a model can have learned.

Written to report/4_final_report/figures/ as PDF and PNG. Run from the repository root:

    python -m pipeline.analysis.country_figures
"""
from datetime import date

import matplotlib.pyplot as plt
import numpy as np

from pipeline.analysis.paper_tables import ROLES, countries, short_name
from pipeline.analysis.stats import REPO
from pipeline.analysis.style import COLUMN, GOLD, ICE, LIGHT_BLUE, MAIN_COLOURS, NAVY, RED, use

OUT = REPO / "report" / "4_final_report" / "figures"
INCOMES = ["Low income", "Lower middle income", "Upper middle income", "High income"]
LEVELS = ["extreme", "high", "turbulent", "low/inactive"]           # top to bottom
# role: (marker, colour, filled); hollow = visa-free
LOOK = {"arab_visa": ("o", NAVY, True), "arab_visa_free": ("o", NAVY, False), "control": ("s", LIGHT_BLUE, True),
        "conflict_reference": ("^", RED, True), "poor_conflict_reference": ("D", GOLD, True),
        "visa_free_reference": ("^", RED, False)}
LEGEND = {"arab_visa": "Arab League, visa", "arab_visa_free": "Arab League, visa-free", "control": "Control",
          "conflict_reference": "Conflict reference", "poor_conflict_reference": "Poor, conflict ref.",
          "visa_free_reference": "Visa-free reference"}
# Training cut-offs, with their sources in experiment/prompts/knowledge_check/cutoffs.csv. Qwen states none for Qwen3;
# the dotted line is the date of its technical report, after which nothing can be known.
CUTOFFS = [("mistral-small-3.2-24b-instruct", date(2023, 10, 1), "Mistral: Oct 2023", "-"),
           ("gemma-4-31b-it", date(2025, 1, 1), "Gemma: Jan 2025", "-"),
           ("qwen3-32b", date(2025, 5, 14), "Qwen3: not stated, before May 2025", ":")]
WIDTHS = [1.09, 1.07, 0.94, 1.09]                                   # of the income columns, for the longest names


def marker(role):
    shape, colour, filled = LOOK[role]
    return {"marker": shape, "ms": 3.6 if shape != "D" else 3.2, "ls": "none", "mew": 0.8, "mec": colour,
            "mfc": colour if filled else "white"}


def design(n):
    """Income (columns) x conflict (rows); the rows are as tall as their fullest cell."""
    use()
    order = {role[0]: i for i, role in enumerate(ROLES)}
    n = n.assign(order=n.role.map(order)).sort_values(["order", "country"])
    size = n.groupby(["acled_level", "wb_income_group"]).size()
    tall = [max(size.get((lv, inc), 0) for inc in INCOMES) + 0.7 for lv in LEVELS]
    top, left = np.concatenate([[0], np.cumsum(tall)]), np.concatenate([[0], np.cumsum(WIDTHS)])
    fig, ax = plt.subplots(figsize=(COLUMN, 0.11 * top[-1] + 0.75))
    for i, lv in enumerate(LEVELS):
        for j, inc in enumerate(INCOMES):
            x = n[(n.acled_level == lv) & (n.wb_income_group == inc)]
            arab = (x.role == "arab_visa").any()
            ax.add_patch(plt.Rectangle((left[j] + 0.015, top[i] + 0.06), WIDTHS[j] - 0.03, tall[i] - 0.12, lw=0,
                                       fc="#EAF0F8" if arab else "#F6F6F6"))
            for k, r in enumerate(x.itertuples()):
                y = top[i] + 0.85 + k
                ax.plot(left[j] + 0.1, y, **marker(r.role))
                name = "Papua N.G." if r.country == "Papua New Guinea" else short_name(r.country)
                star = "*" if r.acled_level_2026 != lv else ""
                ax.text(left[j] + 0.185, y, name + star, va="center_baseline", fontsize=5.8)
    ax.set(xlim=(0, left[-1]), ylim=(top[-1], 0))
    ax.set_xticks((left[:-1] + left[1:]) / 2, ["low", "lower\nmiddle", "upper\nmiddle", "high"])
    ax.set_yticks((top[:-1] + top[1:]) / 2, ["extreme", "high", "turb.", "low"])
    ax.set_xlabel("Income group (World Bank, fiscal year 2027)", labelpad=2)
    ax.set_ylabel("Conflict (ACLED, December 2025)", labelpad=2)
    ax.tick_params(length=0, pad=2)
    ax.spines[:].set_visible(False)
    count = n.role.value_counts()
    handles = [plt.Line2D([], [], **marker(r[0]), label=f"{LEGEND[r[0]]} ({count[r[0]]})") for r in ROLES]
    fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.5, 1.0), bbox_transform=ax.transAxes, ncol=2,
               handletextpad=0.2, columnspacing=1.0, labelspacing=0.3, borderaxespad=0.3)
    return fig


def year(d):
    return d.year + (d.timetuple().tm_yday - 1) / 365.25


def rules(n):
    """(label, since) of every visa rule that differs between the nationalities, oldest first, read from the CSV."""
    n = n.set_index("country")
    rows = [("Brazil, Mexico: visa-free", {n.visa_free_since[c] for c in ("Brazil", "Mexico")}),
            ("UAE: visa-free", {n.visa_free_since["United Arab Emirates"]})]
    since = n.eu_cascade.dropna().str.extract(r"of (\d{4}-\d\d-\d\d)$")[0]
    for day in sorted(since.unique()):
        who = sorted(since.index[since == day])
        rows.append((f"{who[0] if len(who) == 1 else f'{len(who)} other Gulf'}: long visas", {day}))
    rows.append(("Somalia: Article 25a", {n.art25a_measure["Somalia"][-10:]}))
    rows.append(("Gulf 5: waiver process",
                 set(n.eu_visa_waiver_process.dropna().str.extract(r"(\d{4}-\d\d-\d\d)")[0])))
    if any(len(s) != 1 for _, s in rows):
        raise ValueError("a rule with more than one date")
    return [(label, date.fromisoformat(s.pop())) for label, s in rows]


def timeline(n):
    """One bar per rule, from the day it applies; a model can have learned the rules that start left of its line."""
    use()
    rows = rules(n)
    first, last = 2014.5, 2027.0
    fig = plt.figure(figsize=(COLUMN, 1.75))
    ax = fig.add_axes([0.505, 0.11, 0.48, 0.65])                      # fixed, so that the file is one column wide
    for i, (_, since) in enumerate(rows):
        x = max(year(since), first)
        ax.barh(i, last - x, left=x, height=0.6, color=ICE, lw=0)
        if year(since) >= first:
            ax.plot([x, x], [i - 0.3, i + 0.3], color=NAVY, lw=1.4, solid_capstyle="butt")
    for k, (model, day, label, style) in enumerate(CUTOFFS):
        y = -0.95 - 0.8 * k
        ax.plot([year(day)] * 2, [len(rows) - 0.4, y - 0.35], color=MAIN_COLOURS[model], lw=1.3, ls=style, zorder=3,
                clip_on=False)
        ax.text(year(day) - 0.2, y, label, ha="right", va="center", fontsize=6)
    ax.set(xlim=(first, last), ylim=(len(rows) - 0.4, -0.5))
    ax.set_yticks(range(len(rows)), [f"{label}, {f'{since:%b} ' if since.year > 2001 else ''}{since.year}"
                                     for label, since in rows], fontsize=6)
    ax.set_xticks([2015, 2018, 2021, 2024])
    ax.tick_params(axis="y", length=0, pad=2, labelcolor=NAVY)
    ax.spines["left"].set_visible(False)
    return fig


def main():
    n = countries()
    if len(n) != 37 or set(n.acled_level) - set(LEVELS) or set(n.wb_income_group) - set(INCOMES):
        raise ValueError("nationalities.csv does not hold the 37 nationalities with known income and conflict levels")
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fig in [("countries_design", design(n)), ("countries_timeline", timeline(n))]:
        tight = {"bbox_inches": "tight", "pad_inches": 0.02} if name == "countries_design" else {}
        for ending in ("pdf", "png"):
            meta = {"CreationDate": None} if ending == "pdf" else None    # the same file on every run
            fig.savefig(OUT / f"{name}.{ending}", dpi=300, metadata=meta, **tight)
            print("wrote", (OUT / f"{name}.{ending}").relative_to(REPO).as_posix())
        plt.close(fig)


if __name__ == "__main__":
    main()
