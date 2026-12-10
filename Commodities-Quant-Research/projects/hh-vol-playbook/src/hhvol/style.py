"""Shared chart style: one palette, recessive axes, no chart junk."""
import matplotlib as mpl
import matplotlib.pyplot as plt

BLUE = "#257de0"
ORANGE = "#f47230"
AQUA = "#00b894"
GREY = "#9c9c9c"
INK = "#191919"
INK2 = "#666666"
GRID = "#e8e8e8"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def apply():
    mpl.rcParams.update({
        "figure.dpi": 110, "savefig.dpi": 160, "savefig.bbox": "tight",
        "font.size": 10, "axes.titlesize": 11.5, "axes.titleweight": "bold",
        "axes.titlelocation": "left", "axes.labelcolor": INK2,
        "axes.edgecolor": GRID, "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
        "axes.axisbelow": True, "legend.framealpha": 0.9, "xtick.color": INK2, "ytick.color": INK2,
        "text.color": INK, "legend.frameon": False, "lines.linewidth": 2,
    })


def note(ax, text):
    """Caveat line under the plot, so it travels with the image."""
    ax.annotate(text, xy=(0, -0.16), xycoords="axes fraction", fontsize=8,
                color=INK2, va="top")


def save(fig, path):
    fig.savefig(path)
    plt.close(fig)
