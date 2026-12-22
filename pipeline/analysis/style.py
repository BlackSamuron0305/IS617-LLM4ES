"""Look of the paper's figures (result_figures.py, input_tables.py): colours and sizes for print."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

NAVY, GOLD, LIGHT_BLUE, GREY, RED = "#14213D", "#E0A526", "#6C8CC0", "#5C677D", "#C1121F"
COLUMN = 3.03  # width of an ACL column in inches


def use(text=None):
    """matplotlib settings of the figures; text: one size in pt for every text instead of 6.5 to 7.5."""
    sizes = {"font.size": 7, "axes.titlesize": 7.5, "axes.labelsize": 7, "xtick.labelsize": 6.5,
             "ytick.labelsize": 6.5, "legend.fontsize": 6.5}
    plt.rcParams.update({
        **{k: text or size for k, size in sizes.items()}, "font.family": ["DejaVu Sans"], "legend.frameon": False,
        "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": GREY, "axes.linewidth": 0.6,
        "xtick.color": GREY, "ytick.color": GREY, "text.color": NAVY, "axes.labelcolor": NAVY,
        "xtick.major.width": 0.6, "ytick.major.width": 0.6, "pdf.fonttype": 42})


def save(fig, path):
    """Saved at the size it was drawn, not cropped, so the point sizes hold in print; no date, so that every run
    writes the same file."""
    fig.savefig(path, metadata={"CreationDate": None})
    plt.close(fig)
