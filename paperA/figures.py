"""Paper A's figures, drawn from the generated results only (called by paperA.tables).

1. The forcing curve per form: the share of new code forced against sinew, the other terms at their
   means, with the one horizon (H3, D2).
2. Black holes by volume: each chain's black-hole volume share of its evolving code, per form (H4).
3. Sinew's kinds: evolving classes as single core, several cores, gas, too early, per form.
4. How much births explain: effective classes observed, as modelled, and with the other form's
   birth rate (H8).
"""

from __future__ import annotations

import math

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from placement_choice.paper import Paper, point  # noqa: E402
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


def forcing_curve(p: Paper, n: str) -> None:
    fits, pt = p.json(n, "fits.json") or {}, point(p, n)
    if not fits:
        return
    fig, ax = plt.subplots(figsize=(5, 3.4))
    s = np.linspace(0, 60, 300)
    for a, f in fits.items():
        terms = {t["term"]: t["estimate"] for t in (f.get("forcing") or [])}
        means = f.get("forcing_means") or {}
        if "sinew" not in terms:
            continue
        rest = sum(b * (1.0 if k == "one" else means.get(k, 0.0)) for k, b in terms.items() if k != "sinew")
        ax.plot(s, 1 / (1 + np.exp(-(rest + terms["sinew"] * np.log1p(s)))), label=a)
    h = pt.get("horizon")
    if h is not None and math.isfinite(h):
        ax.axvline(h, ls="--", c="grey", lw=1)
        ax.text(h, 0.02, " horizon", color="grey", fontsize=8)
    if not ax.lines:
        plt.close(fig)
        say(p.label(), f"figure1_forcing_{n}: no form's forcing has a sinew term; not drawn")
        return
    ax.axhline(0.5, ls=":", c="grey", lw=0.8)
    ax.set(xlabel="sinew (re-use over core members)", ylabel="share of new code forced", ylim=(0, 1))
    ax.legend(frameon=False)
    _save(p, fig, f"figure1_forcing_{n}")


def black_holes(p: Paper, n: str) -> None:
    fits = p.json(n, "fits.json") or {}
    data = {a: [c["volume past"] / c["volume evolving"] for c in (f.get("per_chain") or []) if c.get("volume evolving")]
            for a, f in fits.items()}
    if not any(data.values()):
        return
    fig, ax = plt.subplots(figsize=(4, 3.4))
    for i, (a, xs) in enumerate(data.items()):
        ax.scatter(np.full(len(xs), i) + np.linspace(-0.12, 0.12, len(xs)), xs, s=18)
        if xs:
            ax.hlines(np.mean(xs), i - 0.25, i + 0.25, colors="black")
    ax.set_xticks(range(len(data)), list(data))
    ax.set(ylabel="black-hole volume share of evolving code", ylim=(0, 1))
    _save(p, fig, f"figure2_black_holes_{n}")


def kinds(p: Paper, n: str) -> None:
    pt = point(p, n)
    arms = sorted({k.rsplit("[", 1)[1].rstrip("]") for k in pt if k.startswith("evolving classes single [")})
    if not arms:
        return
    fig, ax = plt.subplots(figsize=(4.5, 3.4))
    bottom = np.zeros(len(arms))
    for k in ("single", "several", "gas", "early"):
        v = np.array([pt.get(f"evolving classes {k} [{a}]") or 0.0 for a in arms])
        ax.bar(arms, v, bottom=bottom, label=k)
        bottom += v
    ax.set(ylabel="share of evolving classes", ylim=(0, 1))
    ax.legend(frameon=False, fontsize=8)
    _save(p, fig, f"figure3_sinew_kinds_{n}")


def births_explain(p: Paper, n: str) -> None:
    sim = p.json(n, "simulation.json") or {}
    if not sim:
        return
    fig, ax = plt.subplots(figsize=(5, 3.4))
    arms = list(sim)
    runs = ["observed", "model"] + [f"model, {b}'s birth" for b in arms]
    w = 0.8 / len(runs)
    for j, run in enumerate(runs):
        v = []
        for a in arms:
            x = sim[a].get(run)
            v.append(np.nan if x is None else (x["effective"]["mean"] if isinstance(x["effective"], dict) else x["effective"]))
        ax.bar(np.arange(len(arms)) + j * w, v, w, label=run)
    ax.set_xticks(np.arange(len(arms)) + w * (len(runs) - 1) / 2, arms)
    ax.set(ylabel="effective classes")
    ax.legend(frameon=False, fontsize=7)
    _save(p, fig, f"figure4_births_explain_{n}")


def build(p: Paper) -> None:
    for n in p.datasets:
        forcing_curve(p, n)
        black_holes(p, n)
        kinds(p, n)
        births_explain(p, n)
