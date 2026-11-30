"""Paper B's figures, drawn from the generated results only (called by paperB.tables).

1. Where code goes: each model's held-out log probability per choice, the forces against the shape
   and quality metrics, blind guessing as the floor (S2).
2. Which classes cross the horizon: each score's AUC, the coin flip at 0.5 (S2, H12).
3. Forces first: the cross-lagged coefficients, forces to shape against shape to forces, and the same
   for size (S3).
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from placement_choice.paper import Paper  # noqa: E402
from placement_choice.progress import say  # noqa: E402


def _save(p: Paper, fig, stem: str) -> None:
    d = p.out / "figures"
    d.mkdir(exist_ok=True)
    if p.draft:
        fig.text(0.99, 0.01, "DRAFT: exploration data", ha="right", va="bottom", fontsize=8, color="grey")
    fig.tight_layout()
    fig.savefig(d / f"{stem}.png", dpi=200)
    plt.close(fig)
    say(p.label(), f"figure {stem}")


def _bars(p: Paper, stem: str, scores: dict, xlabel: str, ref: float | None) -> None:
    items = sorted(((k, v) for k, v in scores.items() if isinstance(v, float)), key=lambda kv: kv[1])
    if not items:
        return
    fig, ax = plt.subplots(figsize=(5.5, 0.25 * len(items) + 1.2))
    colours = ["tab:red" if k == "forces" else "tab:grey" if k in ("uniform", "size alone") else "tab:blue"
               for k, _ in items]
    ax.barh([k for k, _ in items], [v for _, v in items], color=colours)
    if ref is not None:
        ax.axvline(ref, ls=":", c="black", lw=0.8)
    ax.set(xlabel=xlabel)
    _save(p, fig, stem)


def build(p: Paper) -> None:
    for n in p.datasets:
        fc = p.json(n, "forecast.json") or {}
        for a, v in fc.items():
            w = {k: x for k, x in (v.get("where") or {}).items() if k != "n_choices"}
            _bars(p, f"figure1_where_{n}_{a}", w, "held-out log probability per choice", w.get("uniform"))
            cr = {k: x for k, x in (v.get("crossing") or {}).items() if k not in ("horizon",) and isinstance(x, float)}
            _bars(p, f"figure2_crossing_{n}_{a}", cr, "AUC: crossing the horizon", 0.5)
            s3 = v.get("s3") or {}
            if "forces_to_shape" in s3:
                fig, ax = plt.subplots(figsize=(4.5, 3))
                labels = ["forces → shape", "shape → forces", "forces → size", "size → forces"]
                vals = [s3.get(k) for k in ("forces_to_shape", "shape_to_forces", "forces_to_size", "size_to_forces")]
                ax.bar(labels, [np.nan if x is None else x for x in vals],
                       color=["tab:red", "tab:blue", "tab:red", "tab:grey"])
                ax.axhline(0, c="black", lw=0.6)
                ax.set(ylabel="standardised cross-lag")
                ax.tick_params(axis="x", labelsize=7)
                _save(p, fig, f"figure3_forces_first_{n}_{a}")
