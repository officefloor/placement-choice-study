"""The ICSA paper's figures, drawn from the petclinic exploration's results only (called by
paperICSA.tables). Each is written as PDF (for LaTeX) and PNG (for reading).

1. Births decide where code piles up: per analysis and form, the share of class choices that open a
   new class against the share going into the form's top three classes. (a) as observed; (b) as the
   fitted model replays it, and with the other form's birth rate swapped in (H8), an arrow from one
   to the other.
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from placement_choice.paper import Paper  # noqa: E402
from placement_choice.progress import say  # noqa: E402

# The reference palette's first two categorical slots (dataviz skill), with a marker shape each so
# the forms are told apart in greyscale print too.
STYLE = {"spring": ("Spring", "#2a78d6", "o"), "officefloor": ("OfficeFloor", "#eb6834", "s")}
INK, MUTED = "#222222", "#888888"

plt.rcParams.update({"font.size": 7, "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": MUTED,
                     "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False,
                     "pdf.fonttype": 42})


def _save(p: Paper, fig, stem: str) -> None:
    d = p.out / "figures"
    d.mkdir(exist_ok=True)
    fig.tight_layout(pad=0.3)
    fig.savefig(d / f"{stem}.pdf")
    fig.savefig(d / f"{stem}.png", dpi=300)
    plt.close(fig)
    say(p.label(), f"figure {stem}")


def _mean(x):
    return x["mean"] if isinstance(x, dict) else x


def births_concentration(p: Paper) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(3.5, 1.9), sharey=True)
    drawn = False
    for n in p.datasets:
        pt = p.json(n, "point.json") or {}
        sim = p.json(n, "simulation.json") or {}
        for a, (label, colour, marker) in STYLE.items():
            x, y = pt.get(f"birth rate [{a}]"), pt.get(f"top-3 share [{a}]")
            if x is not None and y is not None:
                ax1.scatter(x, y, s=16, c=colour, marker=marker, edgecolors="white", linewidths=0.6, zorder=3)
                drawn = True
            other = next((b for b in STYLE if b != a), None)
            model, swapped = (sim.get(a) or {}).get("model"), (sim.get(a) or {}).get(f"model, {other}'s birth")
            if model and swapped:
                x0, y0 = _mean(model["births"]), _mean(model["top3"])
                x1, y1 = _mean(swapped["births"]), _mean(swapped["top3"])
                ax2.annotate("", (x1, y1), (x0, y0), arrowprops=dict(arrowstyle="->", color=colour, lw=0.8, alpha=0.7))
                ax2.scatter(x0, y0, s=14, c=colour, marker=marker, edgecolors="white", linewidths=0.6, zorder=3)
    if not drawn:
        plt.close(fig)
        say(p.label(), "figure1_births_concentration: no data; not drawn")
        return
    for ax, title in ((ax1, "(a) observed"), (ax2, "(b) model, births swapped")):
        ax.set(xlim=(0, 1), ylim=(0, 1))
        ax.set_title(title, fontsize=7, color=INK)
        ax.grid(color="#e6e6e6", lw=0.5)
    fig.supxlabel("births (share of class choices opening a new class)", fontsize=7, color=INK)
    ax1.set_ylabel("top-3 share of class choices")
    handles = [plt.Line2D([], [], ls="", marker=m, ms=4, color=c, label=l) for l, c, m in STYLE.values()]
    ax1.legend(handles=handles, frameon=False, fontsize=6, loc="upper right", handletextpad=0.2)
    _save(p, fig, "figure1_births_concentration")


def build(p: Paper) -> None:
    births_concentration(p)
