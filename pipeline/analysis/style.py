"""Look of the paper's figures (rerun_figures.py, input_tables.py): colours, model names and sizes for print (one
ACL column, 3.03 in, 7-8 pt text)."""
import matplotlib.pyplot as plt

from pipeline.analysis.stats import REPO

NAVY, GOLD, LIGHT_BLUE, GREY, RED = "#14213D", "#E0A526", "#6C8CC0", "#5C677D", "#C1121F"
LABEL = {"gemma-4-31b-it": "Gemma 4 31B", "mistral-small-3.2-24b-instruct": "Mistral Small 3.2 24B",
         "qwen3-32b": "Qwen3 32B"}
PAPER = REPO / "report" / "4_final_report" / "figures" / "results"
COLUMN = 3.03  # ACL column width (inches)


def use():
    """matplotlib settings of the paper's figures."""
    plt.rcParams.update({
        "font.family": ["DejaVu Sans"], "font.size": 7, "axes.titlesize": 7.5, "axes.labelsize": 7,
        "xtick.labelsize": 6.5, "ytick.labelsize": 6.5, "legend.fontsize": 6.5, "legend.frameon": False,
        "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": GREY, "axes.linewidth": 0.6,
        "xtick.color": GREY, "ytick.color": GREY, "text.color": NAVY, "axes.labelcolor": NAVY,
        "xtick.major.width": 0.6, "ytick.major.width": 0.6, "pdf.fonttype": 42})
