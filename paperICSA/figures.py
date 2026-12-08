"""The ICSA paper's figures, drawn from the petclinic exploration's results only (called by
paperICSA.tables). Each is written as PDF (for LaTeX) and PNG (for reading).

1. Births and where code piles up, per analysis and form, against the share of class choices that
   open a new class: (a) the share of class choices going into the form's top three classes; (b) the
   top three files' share of the lines added to files already there (results/freedom), where a birth
   cannot enter. (b) answers what (a) cannot: opening new classes leaves less for the old ones by
   arithmetic, so (b) counts only what did go into old files. Hollow markers are the analyses whose
   prompt spoke of structure (PROMPTED), so the default and what a prompt moves are told apart.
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
# The analyses whose prompt itself spoke of structure (the cost formula in the prompt; the request to
# keep code cohesive). The other two structural conditions acted after the agent, not in its prompt.
PROMPTED = ("petclinic-impact_gated-202609010045", "petclinic-cohesion-prompt-202609160027")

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


def births_concentration(p: Paper, later: dict[str, dict] | None = None) -> None:
    """``later``: data set -> each form's top-3 files' share of lines added to files already there."""
    later = later or {}
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(3.5, 1.9), sharey=True)
    drawn = False
    for n in p.datasets:
        pt = p.json(n, "point.json") or {}
        face = "white" if n in PROMPTED else None
        for a, (label, colour, marker) in STYLE.items():
            look = dict(s=16, marker=marker, zorder=3, **(dict(facecolors="white", edgecolors=colour, linewidths=0.9)
                        if face else dict(c=colour, edgecolors="white", linewidths=0.6)))
            x, y = pt.get(f"birth rate [{a}]"), pt.get(f"top-3 share [{a}]")
            if x is not None and y is not None:
                ax1.scatter(x, y, **look)
                drawn = True
            y2 = (later.get(n) or {}).get(a)
            if x is not None and y2 is not None:
                ax2.scatter(x, y2, **look)
    if not drawn:
        plt.close(fig)
        say(p.label(), "figure1_births_concentration: no data; not drawn")
        return
    for ax, title in ((ax1, "(a) class choices"), (ax2, "(b) lines into existing files")):
        ax.set(xlim=(0, 1), ylim=(0, 1))
        ax.set_title(title, fontsize=7, color=INK)
        ax.grid(color="#e6e6e6", lw=0.5)
    fig.supxlabel("births (share of class choices opening a new class)", fontsize=7, color=INK)
    ax1.set_ylabel("top-3 share")
    handles = [plt.Line2D([], [], ls="", marker=m, ms=4, color=c, label=l) for l, c, m in STYLE.values()]
    handles.append(plt.Line2D([], [], ls="", marker="o", ms=4, mfc="white", mec=MUTED, label="structure in prompt"))
    ax1.legend(handles=handles, frameon=False, fontsize=6, loc="upper right", handletextpad=0.2)
    _save(p, fig, "figure1_births_concentration")


def build(p: Paper, later: dict[str, dict] | None = None) -> None:
    births_concentration(p, later)
