"""The analysis of one data set: every part of the model, every hypothesis of PLAN.md §6 it can read,
with intervals from the cluster bootstrap (chains or repositories resampled within each arm).

    python -m placement_choice.model.analyse --dataset NAME [--bootstrap B] [--skip-forecast]

Outputs, in results/model/<dataset>/: ``fits.json`` (every fitted part, per arm), ``hypotheses.json``
and ``hypotheses.csv`` (each estimate, interval, p and reading), ``simulation.json``,
``forecast.json``, ``REPORT.md``, and the manifest. Before the registration every reading is
exploratory: it says whether the hypothesis *would* pass, and is not a verdict.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

from .. import manifest, paths, registry
from ..progress import Progress, phase, say
from . import forecast, parts
from .data import CORE, EXTRA, SHAPE, Cluster, arms_of, load_dataset, load_relevance

OUT = paths.RESULTS / "model"
GAIN = "metrics' gain share"
KINDS = ("gas", "single", "several", "early")


# ---------------------------------------------------------------- the point statistics

def forces_for(ds: dict, clusters: list[Cluster] | None = None) -> list[str]:
    """The core model's forces: the same on any code (PLAN.md §3, §11 row 7)."""
    return list(CORE)


def extended_for(ds: dict) -> list[str]:
    """The core beside the problem's own pull, where the agent runs give it (labelled home, relevance)."""
    return list(CORE) + (list(EXTRA) if ds["kind"] == "chains" else [])


def _mean(xs):
    return float(np.mean(xs)) if len(xs) else None


def _ratio(a, b):
    return a / b if a is not None and b else None


def accretion(clusters: list[Cluster]) -> float | None:
    """Accretion after birth: per class born in the chain, its later class choices per 10 units from
    its birth to the chain's end; the mean over born classes."""
    rates = []
    for c in clusters:
        later: dict[str, int] = {}
        for ch in c.choices:
            b = c.births.get(ch.cls)
            if b and ch.cp > b["cp"]:
                later[ch.cls] = later.get(ch.cls, 0) + 1
        for k, b in c.births.items():
            span = c.last - b["cp"]
            if span > 0:
                rates.append(10 * later.get(k, 0) / span)
    return _mean(rates)


def births_by_kind(clusters: list[Cluster]) -> dict[str, float | None]:
    """Births per class choice, split into logic classes (branching or calls out of the class) and
    data-only classes (neither: fields, accessors, records, exceptions), read in the first tree after
    the birth; and big-planet births: a birth larger than the Tukey fence (Q3 + 1.5 IQR) of the
    chain's earlier births, among births with at least four before them."""
    n = sum(len(c.choices) for c in clusters)
    logic = sum(1 for c in clusters for b in c.births.values() if b["logic"])
    data = sum(1 for c in clusters for b in c.births.values() if not b["logic"])
    flagged, judged = 0, 0
    for c in clusters:
        sizes = []
        for b in sorted(c.births.values(), key=lambda b: b["cp"]):
            if len(sizes) >= 4:
                q1, q3 = np.quantile(sizes, [0.25, 0.75])
                judged += 1
                flagged += b["size"] > q3 + 1.5 * (q3 - q1)
            sizes.append(b["size"])
    return {"logic births per class choice": logic / n if n else None,
            "data-only births per class choice": data / n if n else None,
            "big-planet births share": flagged / judged if judged else None}


def method_level(clusters: list[Cluster]) -> dict[str, float | None]:
    """D4's method level, beside the class level: the share of new-lines placements into a new method,
    and the top-3 share of new-lines placements over methods, per chain."""
    new = [m[1] for c in clusters for m in c.methods]
    top3 = [parts.concentration([m[0] for m in c.methods])["top3"] for c in clusters if c.methods]
    return {"new lines into new methods": _mean(new), "method-level top-3 share": _mean(top3)}


def kinds(clusters: list[Cluster], among) -> dict[str, float | None]:
    """The share of each kind of class (cores.py) at the end, among the classes ``among(c)`` gives."""
    ks = [c.kind_end.get(k, "early") or "early" for c in clusters for k in among(c)]
    return {k: (ks.count(k) / len(ks)) if ks else None for k in KINDS}


def horizon_of(arms: dict[str, list[Cluster]], names: list[str], share: float) -> float:
    """One horizon fitted on every arm together (D2: one ruler for all forms)."""
    every = [c for a in names for c in arms.get(a, [])]
    return parts.horizon(parts.fit_forcing(every), every, share)


def stats(ds: dict, arms: dict[str, list[Cluster]], settings: dict) -> dict[str, float | None]:
    """Every scalar the hypotheses and readings use, from one set of clusters (the data, or a draw)."""
    names = arms_of(ds)
    out: dict[str, float | None] = {}
    share = float(settings["horizon_share"])
    for a in names:
        cl = arms.get(a, [])
        if not cl:
            continue
        ch = parts.fit_choice(cl, CORE)
        fo = parts.fit_forcing(cl)
        out[f"size weight [{a}]"] = ch.coef("size") if ch and "size" in ch.names else None
        out[f"mass weight [{a}]"] = ch.coef("mass") if ch and "mass" in ch.names else None
        out[f"sinew slope [{a}]"] = fo.coef("sinew") if fo and "sinew" in fo.names else None
        out[f"birth rate [{a}]"] = parts.birth_rate(cl)["all"]
        lp = parts.loop(cl)
        out[f"loop gain forced − chosen [{a}]"] = (lp["gain_forced"] - lp["gain_chosen"]
                                                   if lp["gain_forced"] is not None and lp["gain_chosen"] is not None else None)
        mut = [c for x in cl for c in x.choices if c.mutative]
        out[f"home by line [{a}]"] = _mean([(not c.born) and c.feats["home"][c.chosen_index] > 0 for c in mut])
        lab = [c for x in cl for c in x.choices if c.labelled]
        out[f"home by label [{a}]"] = _mean([(not c.born) and c.feats["home_label"][c.chosen_index] > 0 for c in lab])
        added = [np.mean(list(x.added.values())) for x in cl if x.added]
        out[f"new positions per problem [{a}]"] = _mean(added)
        con = [parts.concentration([c.cls for c in x.choices]) for x in cl]
        out[f"top-3 share [{a}]"] = _mean([k["top3"] for k in con])
        out[f"effective classes [{a}]"] = _mean([k["effective"] for k in con])
        out[f"accretion after birth [{a}]"] = accretion(cl)
        for k, v in births_by_kind(cl).items():
            out[f"{k} [{a}]"] = v
        for k, v in method_level(cl).items():
            out[f"{k} [{a}]"] = v
        for k, v in kinds(cl, lambda c: c.evolving()).items():
            out[f"evolving classes {k} [{a}]"] = v
        s3 = forecast.cross_lag(cl)
        out[f"S3 forces first [{a}]"] = s3.get("difference")
        out[f"S3 size follows the forces [{a}]"] = s3.get("size difference")
    present = [a for a in names if arms.get(a)]
    h = horizon_of(arms, present, share) if len(present) > 1 else (
        parts.horizon(parts.fit_forcing(arms[present[0]]), arms[present[0]], share) if present else math.inf)
    out["horizon"] = h if math.isfinite(h) else None
    for a in present:
        g = growth(arms[a], h)
        for k, v in g.items():
            out[f"{k} [{a}]"] = v
        out[f"H10 fill ratio [{a}]"] = _ratio(g["fields gained per choice, black holes"], g["fields gained per choice, others"])
        out[f"H10 link-weight ratio [{a}]"] = _ratio(g["link weight gained per choice, black holes"],
                                                     g["link weight gained per choice, others"])
        ph = parts.past_horizon(arms[a], h)
        out[f"black-hole volume share [{a}]"] = ph["volume share"]
        out[f"evolving classes past the horizon [{a}]"] = ph["share"]
        out[f"receiving classes past the horizon [{a}]"] = ph["share of receiving"]
        out[f"largest black hole's share [{a}]"] = ph["largest share"]
        out[f"new lines swallowed [{a}]"] = ph["new lines swallowed"]
        for k, v in kinds(arms[a], lambda c: {x for x in c.evolving() if math.isfinite(h) and c.sinew_end.get(x, 0) >= h}).items():
            out[f"black holes {k} [{a}]"] = v
    if ds.get("extra_form") and len(present) >= 2:
        X = names[0]
        for b in names[1:]:
            if not (arms.get(X) and arms.get(b)):
                continue
            sx, sb = out.get(f"sinew slope [{X}]"), out.get(f"sinew slope [{b}]")
            out[f"sinew slope, {X} minus {b}"] = sx - sb if sx is not None and sb is not None else None
            out[f"black-hole volume share, {X} over {b}"] = _ratio(out.get(f"black-hole volume share [{X}]"),
                                                                   out.get(f"black-hole volume share [{b}]"))
            bf = parts.fit_birth_arms(arms[X], arms[b])
            out[f"log odds ratio of birth, {X} against {b}"] = bf.coef("arm") if "arm" in bf.names else None
            out[f"top-3 share, {X} over {b}"] = _ratio(out.get(f"top-3 share [{X}]"), out.get(f"top-3 share [{b}]"))
            out[f"effective classes, {X} over {b}"] = _ratio(out.get(f"effective classes [{X}]"),
                                                             out.get(f"effective classes [{b}]"))
    elif len(names) == 2 and all(arms.get(a) for a in names):
        A, B = names
        bf = parts.fit_birth_arms(arms[A], arms[B])
        out["H1 log odds ratio of birth"] = bf.coef("arm") if "arm" in bf.names else None
        sa, sb = out.get(f"size weight [{A}]"), out.get(f"size weight [{B}]")
        out["H2 size weight difference"] = sa - sb if sa is not None and sb is not None else None
        ga, gb = out.get(f"sinew slope [{A}]"), out.get(f"sinew slope [{B}]")
        out["H3 sinew slope difference"] = ga - gb if ga is not None and gb is not None else None
        out["H3 sinew slope ratio"] = ga / gb if ga is not None and gb is not None and ga > 0 and gb > 0 else None
        out["H4 black-hole volume ratio"] = _ratio(out.get(f"black-hole volume share [{A}]"),
                                                   out.get(f"black-hole volume share [{B}]"))
        out["H4 past-horizon count ratio"] = _ratio(out.get(f"evolving classes past the horizon [{A}]"),
                                                    out.get(f"evolving classes past the horizon [{B}]"))
        out["S1 amount ratio"] = _ratio(out.get(f"new positions per problem [{A}]"), out.get(f"new positions per problem [{B}]"))
        out["S1 concentration ratio"] = _ratio(out.get(f"top-3 share [{A}]"), out.get(f"top-3 share [{B}]"))
        out["accretion after birth ratio"] = _ratio(out.get(f"accretion after birth [{A}]"), out.get(f"accretion after birth [{B}]"))
        out["logic births ratio"] = _ratio(out.get(f"logic births per class choice [{A}]"),
                                           out.get(f"logic births per class choice [{B}]"))
    return out


def growth(clusters: list[Cluster], h: float) -> dict[str, float | None]:
    """H10: per evolving class, the fields its encapsulation gained and the link weight it gained, per
    class choice, from its first choice to the end; the mean over black holes (sinew at the end past
    the horizon h) and over the other evolving classes."""
    acc = {"black": {"f": [], "l": []}, "other": {"f": [], "l": []}}
    for c in clusters:
        counts: dict[str, list[int]] = {}
        for ch in c.choices:
            counts.setdefault(ch.cls, []).append(ch.cp)
        for cls, cps in counts.items():
            ser = (c.series or {}).get(cls)
            if len(cps) < 2 or not ser:
                continue
            f0 = l0 = 0.0
            for cp, f, l in ser:
                if cp <= min(cps):
                    f0, l0 = f, l
            _, f1, l1 = ser[-1]
            g = acc["black" if math.isfinite(h) and c.sinew_end.get(cls, 0) >= h else "other"]
            g["f"].append((f1 - f0) / len(cps))
            g["l"].append((l1 - l0) / len(cps))
    return {"fields gained per choice, black holes": _mean(acc["black"]["f"]),
            "fields gained per choice, others": _mean(acc["other"]["f"]),
            "link weight gained per choice, black holes": _mean(acc["black"]["l"]),
            "link weight gained per choice, others": _mean(acc["other"]["l"]),
            "black holes with two or more choices": len(acc["black"]["f"])}


# ---------------------------------------------------------------- the bootstrap

def resample(arms: dict[str, list[Cluster]], rng: np.random.Generator) -> dict[str, list[Cluster]]:
    out = {}
    for a, cl in arms.items():
        idx = rng.integers(len(cl), size=len(cl))
        out[a] = [_renamed(cl[i], k) for k, i in enumerate(idx)]
    return out


def _renamed(c: Cluster, k: int) -> Cluster:
    """A resampled cluster under a name of its own, so a chain drawn twice is two clusters."""
    import copy
    d = copy.copy(c)
    d.name = f"{c.name}#{k}"
    return d


def bootstrap(fn, arms, B: int, seed: int, label: str | None = None) -> dict[str, list[float]]:
    rng = np.random.default_rng(seed)
    draws: dict[str, list[float]] = {}
    prog = Progress(label, total=B, unit="bootstrap draws", every=30) if label else None
    for _ in range(B):
        if prog:
            prog.step()
        try:
            s = fn(resample(arms, rng))
        except (np.linalg.LinAlgError, ValueError, ZeroDivisionError):
            continue
        for k, v in s.items():
            if isinstance(v, (int, float)) and v is not None and math.isfinite(v):
                draws.setdefault(k, []).append(float(v))
    if prog:
        prog.done()
    return draws


def interval(xs: list[float], level: float = 0.95) -> tuple[float | None, float | None]:
    if len(xs) < 10:
        return None, None
    a = (1 - level) / 2
    return float(np.quantile(xs, a)), float(np.quantile(xs, 1 - a))


def p_above(xs: list[float], null: float) -> float | None:
    """One-sided bootstrap p for 'above the null': the share of draws at or below it."""
    if len(xs) < 10:
        return None
    return float((np.sum(np.array(xs) <= null) + 1) / (len(xs) + 1))


def p_below(xs: list[float], null: float) -> float | None:
    if len(xs) < 10:
        return None
    return float((np.sum(np.array(xs) >= null) + 1) / (len(xs) + 1))


# ---------------------------------------------------------------- the hypotheses

FAMILIES = ("paper A", "paper B", "extra forms")


def paper_tests(papers: dict | None, name: str) -> dict[str, set[str]] | None:
    """runs.yaml ``papers``: per family, the hypotheses tested on this data set; None where the data set
    is in no paper (exploration: every row keeps its family, to see what would pass)."""
    out: dict[str, set[str]] = {}
    found = False
    for p in (papers or {}).values():
        hs = (p.get("tests") or {}).get(name)
        if hs is not None:
            found = True
            out.setdefault(p["family"], set()).update(hs)
    return out if found else None


def hypotheses(ds: dict, point: dict, draws: dict, settings: dict, registered: bool,
               papers: dict | None = None) -> list[dict]:
    """The rows of PLAN.md §6. Families: paper A (H1, H3, H4), paper B (S2, H12), the extra forms (C1,
    C2, D1); Holm is applied here within the data set and, across the data sets of a paper, by
    ``placement_choice.model.family`` (runs.yaml ``papers``: which data set tests what; a row of a
    family on a data set that does not test it is read as secondary). ``secondary`` rows are read with
    an interval and a direction; ``reading`` rows are reported, never tested."""
    names = arms_of(ds)
    rows = []

    def row(h, label, key, test, null, family, transform=None, note=""):
        est = point.get(key)
        xs = draws.get(key, [])
        lo, hi = interval(xs)
        p = (p_above if test == "above" else p_below)(xs, null) if test in ("above", "below") else None
        t = transform or (lambda v: v)
        if est is None:
            reading = "not estimable"
        elif lo is None:
            reading = "no interval"
        elif test == "above":
            reading = "would pass" if lo > null else ("reversed" if hi < null else "would not pass")
        elif test == "below":
            reading = "would pass" if hi < null else ("reversed" if lo > null else "would not pass")
        else:
            reading = "descriptive"
        if family == "reading" and reading.startswith("would"):
            reading = "in the direction stated" if reading == "would pass" else "not in the direction stated"
        elif registered and reading.startswith("would"):
            reading = "supported" if reading == "would pass" else "not supported"
        rows.append({"hypothesis": h, "family": family, "what": label, "statistic": key,
                     "estimate": None if est is None else t(est), "lo": None if lo is None else t(lo),
                     "hi": None if hi is None else t(hi), "p": p, "reading": reading, "note": note})

    def describe(h, label, key, note=""):
        row(h, label, key, "describe", None, "reading", note=note)

    two = len(names) == 2 and not ds.get("extra_form")
    if two:
        A, B = names
        row("H1", f"birth: odds of a new class, {A} against {B} (odds ratio)", "H1 log odds ratio of birth",
            "below", 0.0, "paper A", transform=math.exp)
        for a in names:
            row("H3", f"sinew forces: sinew slope of forcing [{a}]", f"sinew slope [{a}]", "above", 0.0, "paper A")
        lo_b, hi_b = (float(x) for x in settings["equivalence_band"])
        d = draws.get("H3 sinew slope ratio", [])
        lo90, hi90 = interval(d, 0.90)
        est = point.get("H3 sinew slope ratio")
        within = lo90 is not None and lo_b < lo90 and hi90 < hi_b
        rows.append({"hypothesis": "H3", "family": "paper A",
                     "what": f"one law: slope ratio {A} over {B} inside {lo_b} to {hi_b} (90% interval)",
                     "statistic": "H3 sinew slope ratio", "estimate": est, "lo": lo90, "hi": hi90, "p": None,
                     "reading": ("not estimable" if est is None else ("supported" if registered and within else
                                 "not supported" if registered else "would pass" if within else "would not pass")),
                     "note": "equivalence (D7): the band is set by power at the freeze"})
        row("H4", f"past the horizon: black-hole volume share of evolving code, {A} over {B}", "H4 black-hole volume ratio",
            "above", 1.0, "paper A", note="one horizon fitted on every arm (D2); evolving: new lines in two or more units")
        row("H2", f"pull of size: size weight, {A} minus {B}", "H2 size weight difference", "above", 0.0, "reading",
            note="a reading (D1): size is a symptom")
        describe("H4", f"evolving classes past the horizon, {A} over {B}", "H4 past-horizon count ratio")
        describe("H8", f"accretion after birth (later class choices per 10 units), {A} over {B}", "accretion after birth ratio",
                 note="the counterweight to births")
        describe("H1", f"logic births per class choice, {A} over {B}", "logic births ratio", note="births by kind")
        row("S1", f"amount of new code per problem, {A} over {B}", "S1 amount ratio", "describe", None, "secondary",
            note="inside 0.8 to 1.25 for 'same amount'")
        row("S1", f"top-3 concentration, {A} over {B}", "S1 concentration ratio", "describe", None, "secondary",
            note="outside 0.8 to 1.25 for 'different place'")
    elif ds.get("extra_form"):
        X = names[0]
        for b in names[1:]:
            if ds["extra_form"] == "C":
                row("C1", f"no injection: sinew slope, {X} minus {b}", f"sinew slope, {X} minus {b}", "above", 0.0,
                    "extra forms")
                row("C2", f"no injection: black-hole volume share, {X} over {b}", f"black-hole volume share, {X} over {b}",
                    "above", 1.0, "extra forms")
            else:
                row("D1", f"no encapsulation: odds of a new class, {X} against {b} (odds ratio)",
                    f"log odds ratio of birth, {X} against {b}", "above", 0.0, "extra forms", transform=math.exp)
                describe("D", f"no encapsulation: sinew slope, {X} minus {b}", f"sinew slope, {X} minus {b}",
                         note="a reading: its data are public, so sinew (a class's own members) is low by definition")
                row("H8", f"Run D, the highest birth rate, least concentrated: top-3 share, {X} over {b}",
                    f"top-3 share, {X} over {b}", "below", 1.0, "reading",
                    note="births carry concentration: below 1 if D is the least concentrated")
                row("H8", f"Run D least concentrated: effective classes, {X} over {b}",
                    f"effective classes, {X} over {b}", "above", 1.0, "reading", note="above 1 if D spreads most")
    else:
        row("H11/H13", "sinew forces in histories: sinew slope", "sinew slope [history]", "above", 0.0, "secondary")
    for a in names:
        if two:
            row("H5", f"mutative code goes home: class choices of editing units into a class they edit [{a}]",
                f"home by line [{a}]", "describe", None, "secondary", note="home by line")
            describe("H5", f"the same by the stream's labels [{a}]", f"home by label [{a}]")
        row("H7", f"the loop: sinew gained, forced minus chosen [{a}]", f"loop gain forced − chosen [{a}]",
            "above", 0.0, "secondary")
        row("H10", f"black holes fill their encapsulation faster: fields gained per choice, over others' [{a}]",
            f"H10 fill ratio [{a}]", "above", 1.0, "secondary")
        row("H10", f"black holes add link weight faster: link weight gained per choice, over others' [{a}]",
            f"H10 link-weight ratio [{a}]", "above", 1.0, "secondary")
        row("S3", f"forces first, shape follows (standardised, forces→shape minus shape→forces) [{a}]",
            f"S3 forces first [{a}]", "above", 0.0, "reading")
        row("S3", f"size follows the forces (forces→size minus size→forces) [{a}]",
            f"S3 size follows the forces [{a}]", "above", 0.0, "reading", note="D1")
        describe("H4", f"black-hole volume share of evolving code [{a}]", f"black-hole volume share [{a}]")
        describe("H4", f"receiving classes past the horizon [{a}]", f"receiving classes past the horizon [{a}]")
        describe("H4", f"largest black hole's share of evolving code [{a}]", f"largest black hole's share [{a}]")
        describe("H4", f"new lines placed into classes already past the horizon [{a}]", f"new lines swallowed [{a}]")
        describe("H8", f"accretion after birth: later class choices per 10 units [{a}]", f"accretion after birth [{a}]")
        describe("births", f"logic births per class choice [{a}]", f"logic births per class choice [{a}]")
        describe("births", f"data-only births per class choice [{a}]", f"data-only births per class choice [{a}]")
        describe("births", f"big-planet births (beyond the chain's earlier births) [{a}]", f"big-planet births share [{a}]",
                 note="a flag of concentration: warn, not prevent")
        describe("D4", f"method level: new lines into new methods [{a}]", f"new lines into new methods [{a}]")
        describe("D4", f"method level: top-3 share over methods [{a}]", f"method-level top-3 share [{a}]")
        for k in KINDS:
            describe("sinew", f"evolving classes that are {k} at the end [{a}]", f"evolving classes {k} [{a}]")
        for k in ("single", "several", "gas"):
            describe("sinew", f"black holes that are {k} at the end [{a}]", f"black holes {k} [{a}]")
    share = float(settings.get("adds_little_share", 0.1))
    for a in names:
        row("S2", f"where code goes: forces minus the best metric, log probability per choice [{a}]",
            f"S2 forces minus best metric [{a}]", "above", 0.0, "paper B")
        row("S2", f"adds little: the metrics' gain over the forces, as a share of the forces' gain over guessing [{a}]",
            f"S2 metrics' gain share [{a}]", "below", share, "paper B", note=f"under {share} (D8)")
        row("S2", f"crossing the horizon: forces' AUC minus the best metric's [{a}]", f"S2 AUC forces minus best metric [{a}]",
            "above", 0.0, "paper B")
        row("H12", f"forecasting the black hole: forces' AUC minus the hotspot's [{a}]", f"H12 AUC forces minus hotspot [{a}]",
            "above", 0.0, "paper B")
        row("H12", f"forecasting the black hole: forces' AUC minus size alone's [{a}]", f"H12 AUC forces minus size [{a}]",
            "above", 0.0, "reading", note="a reading (D1)")
        row("H9", f"shape's gain over the forces, as a share of the forces' gain over guessing [{a}]",
            f"H9 shape gain share [{a}]", "below", share, "reading", note=f"supports the forces under {share}")
    tested = paper_tests(papers, ds["name"])
    if tested is not None:
        for r in rows:
            if r["family"] in FAMILIES and r["hypothesis"] not in tested.get(r["family"], set()):
                r["family"] = "secondary"
                r["note"] = (r["note"] + "; " if r["note"] else "") + "not tested on this data set (runs.yaml papers)"
    for fam in FAMILIES:
        holm(rows, fam)
    return rows


def h8_rows(rows: list[dict], sim: dict) -> None:
    """H8 (how much births explain), from the simulation: the model's effective classes over the
    observed, per arm, and the share of the gap between the arms closed by swapping their birth rates.
    Point readings beside the simulation's own intervals (simulation.json)."""
    arms = list(sim)
    for a in arms:
        obs, mod = sim[a]["observed"]["effective"], sim[a]["model"]["effective"]["mean"]
        rows.append({"hypothesis": "H8", "family": "reading", "what": f"the model's effective classes over the observed [{a}]",
                     "statistic": f"H8 model over observed [{a}]", "estimate": mod / obs if obs else None, "lo": None,
                     "hi": None, "p": None, "reading": "descriptive", "note": "near 1: the model reproduces it"})
        for b in arms:
            key = f"model, {b}'s birth"
            if b == a or key not in sim[a]:
                continue
            gap = sim[b]["observed"]["effective"] - obs
            closed = (sim[a][key]["effective"]["mean"] - mod) / gap if gap else None
            rows.append({"hypothesis": "H8", "family": "reading",
                         "what": f"share of the gap to {b} closed by {b}'s birth rate [{a}]",
                         "statistic": f"H8 gap closed by swapping births [{a}]", "estimate": closed, "lo": None,
                         "hi": None, "p": None, "reading": "descriptive", "note": "0 none, 1 all"})


def holm(rows: list[dict], family: str, alpha: float = 0.05) -> None:
    """Holm's step-down over the family's hypotheses. A hypothesis read on several rows (H3's two slopes,
    S2's three parts, a test per arm) counts once, by its largest p: it passes only if all its parts do."""
    fam = [r for r in rows if r["family"] == family and r["p"] is not None]
    if not fam:
        return
    worst: dict[str, float] = {}
    for r in fam:
        worst[r["hypothesis"]] = max(worst.get(r["hypothesis"], 0.0), r["p"])
    order = sorted(worst.items(), key=lambda kv: kv[1])
    m = len(order)
    decided, stop = {}, False
    for i, (h, p) in enumerate(order):
        thr = alpha / (m - i)
        stop = stop or p > thr
        decided[h] = ("not rejected" if stop else "rejected", thr)
    for r in fam:
        r["holm"], r["holm_threshold"] = decided[r["hypothesis"]]


# ---------------------------------------------------------------- simulation, H8, H9

def simulation(ds: dict, arms: dict[str, list[Cluster]], settings: dict, seed: int) -> dict:
    rng = np.random.default_rng(seed)
    n = int(settings.get("simulations", 200))
    share = float(settings["horizon_share"])
    names = arms_of(ds)
    models = {a: parts.build(arms[a], CORE, share) for a in names if arms.get(a)}
    runs = sum(2 + sum(1 for b in names if b != a and models.get(b)) for a in models if models[a])
    prog = Progress(f"analyse {ds['name']}", total=runs * n, unit="simulated replays of every chain", every=30)
    tick = lambda: prog.step()
    out = {}
    for a in names:
        m = models.get(a)
        if m is None:
            continue
        res = {"observed": parts.observed_summary(arms[a], m.horizon),
               "model": parts.simulate_many(arms[a], m, rng, n, tick),
               "model, no sinew loop": parts.simulate_many(arms[a], m, rng, n, tick, loop_on=False)}
        for b in names:
            if b != a and models.get(b):
                res[f"model, {b}'s birth"] = parts.simulate_many(arms[a], m, rng, n, tick, birth=models[b].birth)
        res["horizon"] = m.horizon if math.isfinite(m.horizon) else None
        res["birth"] = m.birth.table()
        out[a] = res
    prog.done()
    return out


def shape_pull(ds: dict, arms: dict[str, list[Cluster]]) -> dict:
    """H9 in the fitting data: shape's weight in the choice beside the core forces, and the
    likelihood-ratio statistic for adding it (the held-out reading is in the forecasts)."""
    out = {}
    for a, cl in arms.items():
        base = parts.fit_choice(cl, CORE)
        full = parts.fit_choice(cl, CORE + SHAPE)
        if base is None or full is None:
            continue
        out[a] = {"forces": base.table(), "forces + shape": full.table(),
                  "lr": 2 * (full.loglik - base.loglik), "df": len(full.names) - len(base.names)}
    return out


def forecasts(ds: dict, arms: dict[str, list[Cluster]], settings: dict, seed: int, B: int) -> tuple[dict, dict, dict]:
    """The forecasts per arm, and the S2, H12 and H9 statistics with their bootstrap draws. The models
    are fitted once on the training parts; the intervals resample chains (or repositories) over their
    held-out scores. The best metric is the one best on the whole data, kept fixed in every draw."""
    rng = np.random.default_rng(seed)
    share = float(settings["horizon_share"])
    out, point, draws = {}, {}, {}
    forces = [f for f in CORE if f != "size"]
    n_sims = int(settings.get("simulations", 200)) // 4 or 10
    specs = forecast.model_specs(CORE)
    total = sum(len(specs) + n_sims * len(cl) + B for cl in arms.values())
    prog = Progress(f"analyse {ds['name']}", total=total,
                    unit="forecast steps (model fits, simulated futures, resamples)", every=30)
    for a, cl in arms.items():
        train = [c.training() for c in cl]
        fits = forecast.fit_training(cl, specs, tick=lambda nm: prog.step(note=f"[{a}] fitted {nm}"))
        where = forecast.score_where(cl, fits)
        model = parts.build(train, forces, share, forcing_terms=forecast.FORCING_B)
        before = prog.n
        cross = forecast.score_crossing(cl, model, rng, n_sims, tick=lambda c: prog.step(note=f"[{a}] simulating {c}"))
        prog.n = before + n_sims * len(cl)            # a chain with no snapshot or horizon is not simulated
        metric_names = forecast.METRICS + ["metrics"]
        best_where = max((k for k in metric_names if where.get(k) is not None), key=lambda k: where[k], default=None)
        best_auc = max((k for k in forecast.METRICS if cross.get(k) is not None), key=lambda k: cross[k], default=None)

        def gain_share(w: dict, more: str):
            f, u, x = w.get("forces"), w.get("uniform"), w.get(more)
            return (x - f) / (f - u) if None not in (f, u, x) and f - u > 0 else None

        def stat(w: dict, c: dict) -> dict:
            f = w.get("forces")
            cf = c.get("forces")
            return {
                f"S2 forces minus best metric [{a}]": f - w[best_where] if f is not None and best_where and w.get(best_where) is not None else None,
                f"S2 metrics' gain share [{a}]": gain_share(w, "forces + metrics"),
                f"S2 AUC forces minus best metric [{a}]": cf - c[best_auc] if cf is not None and best_auc and c.get(best_auc) is not None else None,
                f"H12 AUC forces minus size [{a}]": cf - c["size alone"] if cf is not None and c.get("size alone") is not None else None,
                f"H12 AUC forces minus hotspot [{a}]": cf - c["changes"] if cf is not None and c.get("changes") is not None else None,
                f"H9 shape gain share [{a}]": gain_share(w, "forces + shape"),
            }

        names = [c.name for c in cl]
        say(f"analyse {ds['name']}", f"forecasts [{a}]: models fitted, {B} resamples of the held-out scores")
        point.update(stat({k: v for k, v in where.items() if k not in ("per_cluster", "n_choices")},
                          {k: v for k, v in cross.items() if k not in ("scores",)}))
        for _ in range(B):
            prog.step(note=f"[{a}] resampling")
            pick = [names[i] for i in rng.integers(len(names), size=len(names))]
            w = forecast.where_draw(where["per_cluster"], pick)
            c = forecast.crossing_draw(cross.get("scores", []), pick)
            for k, v in stat(w, c).items():
                if v is not None and math.isfinite(v):
                    draws.setdefault(k, []).append(float(v))
        out[a] = {"where": {k: v for k, v in where.items() if k != "per_cluster"}, "where_per_cluster": where["per_cluster"],
                  "crossing": cross, "s3": forecast.cross_lag(cl), "best metric (where)": best_where,
                  "best metric (crossing)": best_auc,
                  "forces minus best metric": point.get(f"S2 forces minus best metric [{a}]"),
                  GAIN: point.get(f"S2 metrics' gain share [{a}]"), "adds_little_share": settings.get("adds_little_share")}
    prog.done()
    return out, point, draws


# ---------------------------------------------------------------- the report

def fmt(v, digits=2):
    if v is None:
        return "–"
    if isinstance(v, float):
        if math.isinf(v):
            return "∞"
        return f"{v:.{digits}f}"
    return str(v)


def report(ds: dict, out: Path, point: dict, hyp: list[dict], fits: dict, sim: dict, shp: dict, fc: dict,
           settings: dict, registered: bool, counts: dict) -> str:
    L = [f"# {ds['name']}: the model", "",
         f"Role: **{ds['role']}**. " + ("Readings are verdicts (registered)." if registered else
                                        "Before the registration: every reading is exploratory, not a verdict."),
         "", "Generated by `python -m placement_choice.model.analyse`; every number here is in the JSON beside it "
         "(`hypotheses.json`, `fits.json`, `simulation.json`, `forecast.json`), and `manifest.json` says how it was made.",
         "", "## The data", ""]
    for a, c in counts.items():
        L.append(f"- {a}: {c['clusters']} {'repositories' if ds['kind'] == 'history' else 'chains'}, "
                 f"{c['choices']} class choices of new lines, {c['births']} births, {c['forced']} forced")
    L += ["", "Settings (the decisions of PLAN.md §10 at their values): " +
          ", ".join(f"{k} = {v}" for k, v in settings.items())]
    titles = {"paper A": "Paper A: tested (Holm over H1, H3, H4)", "paper B": "Paper B: tested (Holm over S2, H12)",
              "extra forms": "Extra forms: tested (Holm across Runs C and D: `placement_choice.model.family`)",
              "secondary": "Secondary: read with an interval and a direction", "reading": "Readings: reported, not tested"}
    for fam, title in titles.items():
        rs = [r for r in hyp if r["family"] == fam]
        if not rs:
            continue
        L += ["", f"## {title}", "", "| | What | Estimate | 95% interval | p | Reading |", "|---|---|---|---|---|---|"]
        for r in rs:
            L.append(f"| {r['hypothesis']} | {r['what']} | {fmt(r['estimate'])} | {fmt(r['lo'])} to {fmt(r['hi'])} | "
                     f"{fmt(r['p'], 3)} | {r['reading']}{' (Holm: ' + r['holm'] + ')' if r.get('holm') else ''} |")
    L += ["", "## Each arm's parts", ""]
    for a, f in fits.items():
        L += [f"### {a}", "", f"Birth rate: {fmt(f['birth_rate']['all'])} (units that edit no existing line "
              f"{fmt(f['birth_rate']['additive'])}, units that do {fmt(f['birth_rate']['mutative'])}).", "",
              "| Part | Term | Estimate | 95% interval |", "|---|---|---|---|"]
        for part in ("birth", "choice", "choice, extended", "forcing"):
            for t in f.get(part) or []:
                L.append(f"| {part} | {t['term']} | {fmt(t['estimate'])} | {fmt(t['lo'])} to {fmt(t['hi'])} |")
        lp = f["loop"]
        L += ["", f"Loop: sinew gained per forced choice {fmt(lp['gain_forced'])} ({lp['n_forced']}), per chosen one "
              f"{fmt(lp['gain_chosen'])} ({lp['n_chosen']}). Event horizon: sinew {fmt(f['horizon'], 1)}.", ""]
    if sim:
        L += ["## Simulation (H8)", "", "| Arm | Run | Effective classes | Top-3 share | New classes | Forced | Past horizon per chain |",
              "|---|---|---|---|---|---|---|"]
        for a, res in sim.items():
            for k, v in res.items():
                if k in ("horizon", "birth"):
                    continue
                cell = lambda x: fmt(x["mean"]) + f" ({fmt(x['lo'])}–{fmt(x['hi'])})" if isinstance(x, dict) else fmt(x)
                L.append(f"| {a} | {k} | " + " | ".join(cell(v[m]) for m in ("effective", "top3", "births", "forced",
                                                                              "past_horizon")) + " |")
        L.append("")
    if shp:
        L += ["## Shape beside the forces (H9)", ""]
        for a, v in shp.items():
            terms = ", ".join(f"{t['term']} {fmt(t['estimate'])}" for t in v["forces + shape"] if t["term"] in SHAPE)
            L.append(f"- {a}: likelihood ratio {fmt(v['lr'], 1)} on {v['df']} terms; shape weights: {terms}")
        L.append("")
    if fc:
        L += ["## Forecasts from the split (S2, H12, S3)", ""]
        for a, v in fc.items():
            w = v["where"]
            L.append(f"### {a}")
            L.append("")
            L.append(f"Where held-out code goes: mean log probability per choice ({w.get('n_choices')} choices), higher is better:")
            L.append("")
            for k, x in sorted(((k, x) for k, x in w.items() if k != "n_choices"), key=lambda kv: -(kv[1] or -1e9)):
                L.append(f"- {k}: {fmt(x, 3)}")
            L += ["", f"Forces minus the best metric: {fmt(v['forces minus best metric'], 3)}; the metrics' gain over the "
                  f"forces as a share of the forces' gain over guessing: {fmt(v[GAIN], 3)} (adds little under "
                  f"{v['adds_little_share']}).", ""]
            cr = v["crossing"]
            if "note" in cr:
                L.append(f"Crossing the horizon: {cr['note']}.")
            else:
                L.append(f"Crossing the horizon (sinew {fmt(cr['horizon'], 1)}): {cr['crossing']} of {cr['classes']} evolving classes "
                         f"crossed; AUC forces {fmt(cr['forces'])}, size alone {fmt(cr['size alone'])}, hotspot "
                         f"{fmt(cr.get('changes'))}; " + ", ".join(f"{k} {fmt(cr.get(k))}" for k in forecast.METRICS
                                                                 if k != "changes"))
            s3 = v["s3"]
            L += ["", f"S3: {s3}", ""]
    L += ["## How some rows are read", "",
          "- The core model (mass, size, home by line, sinew) is the same on any code; handlers are not read. The "
          "extended choice beside it adds the labelled home and problem relevance (D5) where the agent runs give them.",
          "- Evolving classes received new lines in at least two units. Black holes are evolving classes whose sinew "
          "reached the horizon, one horizon fitted on every arm (D2). H4 is read by volume (size at the end).",
          "- Sinew is re-use beyond chance over a class's core members (cores.py); its kinds: gas (no core), single, "
          "several (two masses in one space), early (too few changes for a core to show).",
          "- Births by kind: logic classes branch or call out of the class in the first tree after the birth; the "
          "others are data-only. Big-planet births lie beyond the Tukey fence of the chain's earlier births. Both are "
          "provisional lines, to be frozen before the tag.",
          "- S2, H12 and H9: the models are fitted once on the training parts, size left out of the forces (D1); the "
          "intervals resample chains or repositories over their held-out scores (the fits are not redone in each draw).",
          "- H8's rows are point readings from the simulation; its intervals are in the simulation table.", ""]
    text = "\n".join(L) + "\n"
    (out / "REPORT.md").write_text(text)
    return text


# ---------------------------------------------------------------- one data set

def analyse(name: str, B: int | None = None, skip_forecast: bool = False) -> Path:
    reg = registry.load()
    ds = registry.dataset(reg, name)
    settings = registry.model(reg)
    registered = registry.registered(reg["registration_tag"])
    seed = int(settings["seed"])
    B = B if B is not None else int(settings["bootstrap_confirm" if ds["role"] == "confirmation" else "bootstrap"])
    relevance = load_relevance(ds.get("stream"))
    with phase(f"analyse {name}", "loading the measured tables", kind=f"loading {ds['kind']}"):
        arms = load_dataset(ds, settings, relevance, seed)
    if not arms:
        raise SystemExit(f"{name}: nothing measured (run the measure step first)")
    return write(ds, arms, settings, OUT / name, B, seed, registered, reg.get("papers"), bool(relevance), skip_forecast)


def write(ds: dict, arms: dict[str, list[Cluster]], settings: dict, out: Path, B: int, seed: int, registered: bool,
          papers: dict | None = None, judged: bool = False, skip_forecast: bool = False) -> Path:
    """Every output of one data set's analysis, from its clusters, into ``out``."""
    name = ds["name"]
    out.mkdir(parents=True, exist_ok=True)
    counts = {a: {"clusters": len(cl), "choices": sum(len(c.choices) for c in cl),
                  "births": sum(ch.born for c in cl for ch in c.choices),
                  "forced": sum(ch.forced for c in cl for ch in c.choices)} for a, cl in arms.items()}
    label = f"analyse {name}"
    say(label, ", ".join(f"{a}: {c['clusters']} {'repositories' if ds['kind'] == 'history' else 'chains'}, "
                         f"{c['choices']} class choices" for a, c in counts.items()))
    with phase(label, "the point estimates", items=sum(c["choices"] for c in counts.values()), kind="point estimates"):
        point = stats(ds, arms, settings)
    draws = bootstrap(lambda x: stats(ds, x, settings), arms, B, seed, label=label)
    fc = {}
    if not skip_forecast:
        fc, fpoint, fdraws = forecasts(ds, arms, settings, seed + 2, B)
        point.update(fpoint)
        draws.update(fdraws)
    hyp = hypotheses(ds, point, draws, settings, registered, papers)
    sim = simulation(ds, arms, settings, seed + 1) if ds["kind"] == "chains" else {}
    h8_rows(hyp, sim)
    share = float(settings["horizon_share"])
    fits = {}
    for a, cl in arms.items():
        b, c, f = parts.fit_birth(cl), parts.fit_choice(cl, forces_for(ds, cl)), parts.fit_forcing(cl)
        e = parts.fit_choice(cl, extended_for(ds)) if extended_for(ds) != forces_for(ds) else None
        lp = parts.loop(cl)
        fits[a] = {"birth": b.table(), "choice": c.table() if c else None,
                   "choice, extended": e.table() if e else None, "forcing": f.table() if f else None,
                   "birth_rate": parts.birth_rate(cl), "horizon": parts.horizon(f, cl, share),
                   "loop": {k: v for k, v in lp.items() if not k.startswith("gains")},
                   # for the papers' figures: the forcing terms' means (the curve at the other terms' means)
                   # and each chain at its end against the common horizon
                   "forcing_means": dict(zip(parts.FORCING_TERMS, parts.forcing_rows(cl)[0].mean(0).tolist()))
                   if f else None,
                   "per_chain": parts.past_horizon(cl, point["horizon"] if point.get("horizon") is not None
                                                   else math.inf)["per_chain"],
                   "choice_n": c.n if c else 0, "forcing_n": f.n if f else 0,
                   "converged": {"birth": b.converged, "choice": c.converged if c else None,
                                 "forcing": f.converged if f else None}}
    shp = shape_pull(ds, arms)
    dump = lambda p, x: (out / p).write_text(json.dumps(x, indent=1, default=_json) + "\n")
    dump("point.json", point)
    dump("hypotheses.json", hyp)
    dump("fits.json", fits)
    dump("simulation.json", sim)
    dump("shape_pull.json", shp)
    dump("forecast.json", fc)
    with (out / "hypotheses.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["hypothesis", "family", "what", "statistic", "estimate", "lo", "hi", "p",
                                          "reading", "holm", "holm_threshold", "note"], lineterminator="\n",
                           extrasaction="ignore")
        w.writeheader()
        w.writerows(hyp)
    report(ds, out, point, hyp, fits, sim, shp, fc, settings, registered, counts)
    manifest.write(out, "model analyse", inputs={"measure": paths.RESULTS / "measure" / name},
                   seeds={"bootstrap": seed, "simulation": seed + 1, "forecast": seed + 2},
                   settings={**settings, "bootstrap_draws": B, "relevance judged": judged},
                   extra={"counts": counts, "registered": registered})
    return out


def _json(o):
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, float) and math.isinf(o):
        return None
    return str(o)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", nargs="+", required=True)
    ap.add_argument("--bootstrap", type=int)
    ap.add_argument("--skip-forecast", action="store_true")
    a = ap.parse_args()
    for name in a.dataset:
        print(f"{name}: {analyse(name, a.bootstrap, a.skip_forecast)}", flush=True)


if __name__ == "__main__":
    main()
