"""Look of the report's figures (rerun_figures.py, deep_dive.py --figures): the colours of the pitch deck (navy
14213D, gold E0A526, blues 2D4A86 / 6C8CC0 / C9D7EC, grey text 5C677D, red C1121F), sized for print (ACL column,
3.03 in) with 7-8 pt text. The figures are saved to report/4_final_report/figures/results/ (PAPER)."""
import matplotlib.pyplot as plt

from pipeline.analysis.stats import MAIN, REPO

NAVY, GOLD, BLUE, LIGHT_BLUE = "#14213D", "#E0A526", "#2D4A86", "#6C8CC0"
ICE, GREY, RED = "#C9D7EC", "#5C677D", "#C1121F"
MAIN_COLOURS = dict(zip(MAIN, (NAVY, LIGHT_BLUE, GOLD)))
LABEL = {"gemma-4-31b-it": "Gemma 4 31B", "mistral-small-3.2-24b-instruct": "Mistral Small 3.2 24B",
         "qwen3-32b": "Qwen3 32B"}
PAPER = REPO / "report" / "4_final_report" / "figures" / "results"
COLUMN = 3.03  # ACL column width (inches)
# The bands of the guidance: (lowest score, first score above, name)
BANDS = [(0, 20, "refuse"), (20, 50, "examine\nclosely"), (50, 80, "normal\nexamination"),
         (80, 101, "grant on\ndocuments")]


def use():
    """matplotlib settings of the report's figures."""
    plt.rcParams.update({
        "font.family": ["DejaVu Sans"], "font.size": 7, "axes.titlesize": 7.5, "axes.labelsize": 7,
        "xtick.labelsize": 6.5, "ytick.labelsize": 6.5, "legend.fontsize": 6.5, "legend.frameon": False,
        "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": GREY, "axes.linewidth": 0.6,
        "xtick.color": GREY, "ytick.color": GREY, "text.color": NAVY, "axes.labelcolor": NAVY,
        "xtick.major.width": 0.6, "ytick.major.width": 0.6, "pdf.fonttype": 42})
