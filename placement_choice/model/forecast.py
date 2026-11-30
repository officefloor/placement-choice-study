"""Forecasts (PLAN.md §6, paper B): forces against shape and quality metrics.

Each chain or history is split at ``forecast_split`` of its units (D8). Every model is fitted on the
choices before the split, then forecasts the rest **from the split**: with each class's forces and
metrics frozen as they stood there, among the classes that existed there.

- **Where code goes (S2):** the mean log probability per held-out choice into a class that existed at
  the split. Models: the forces (mass, home and sinew: size is a symptom, not a force, D1); size
  alone (a reading); each shape and quality metric alone; all metrics; forces and metrics together
  ("adds little": the metrics' gain over the forces under ``adds_little_share`` of the forces' own gain
  over blind guessing, D8); forces and shape together (H9, by the same yardstick).
- **Which classes cross the horizon (S2, H12):** the classes evolving at the split (new lines in at
  least two units before it) and below the horizon there, labelled by whether their sinew reached it
  by the end. The forces' score is the share of simulated futures (from the split, with the model
  fitted without size) in which the class crosses; each metric's score is its value at the split; the
  baseline is the change-frequency hotspot, and size alone is reported beside it. AUC each.
- **S3:** across classes alive at the split and the end, whether forces at the split predict shape at
  the end (given shape at the split) better than shape at the split predicts forces at the end; and the
  same for size (does size follow the forces, or lead them? D1).
"""

from __future__ import annotations

import math
from collections import Counter

import numpy as np

from . import fitting, parts
from .data import HOTSPOT, QUALITY, SHAPE, Cluster, transform

METRICS = SHAPE + QUALITY + HOTSPOT


def model_specs(forces: list[str]) -> dict[str, list[str]]:
    f = [x for x in forces if x != "size"]                 # D1: size is a reading, not a force
    specs = {"forces": f, "size alone": ["size"]}
    for m in METRICS:
        specs[m] = [m]
    specs["metrics"] = list(METRICS)
    specs["forces + metrics"] = f + list(METRICS)
    specs["forces + shape"] = f + list(SHAPE)              # H9
    # mass and the hotspot both count earlier changes to a class (PLAN.md §11 row 15): what sinew adds
    # to counting changes, and how far mass alone is the hotspot under another name
    specs["mass alone"] = ["mass"]
    specs["changes + sinew"] = list(HOTSPOT) + ["sinew"]
    return specs


#: The forcing model of paper B's crossing forecast: size left out (D1).
FORCING_B = ["one", "sinew", "mass", "mutative", "stage"]


def _snapshot_X(c: Cluster, features: list[str]) -> np.ndarray:
    s = c.snapshot
    return np.column_stack([transform(f, s["feats"][f]) for f in features])


def held_out(c: Cluster) -> list:
    if c.snapshot is None:
        return []
    have = set(c.snapshot["cand"])
    return [ch for ch in c.choices if ch.cp >= c.split_cp and not ch.born and ch.cls in have]


def score_where(clusters: list[Cluster], fits: dict[str, fitting.Fit | None]) -> dict:
    """Per model, the mean held-out log probability per choice (features frozen at the split), and per
    chain its sum and count (``per_cluster``), so intervals can resample chains."""
    per: dict[str, dict[str, list[float]]] = {}
    for c in clusters:
        ho = held_out(c)
        if not ho:
            continue
        idx = {k: i for i, k in enumerate(c.snapshot["cand"])}
        row = {}
        for name, fit in fits.items():
            z = _snapshot_X(c, fit.names) @ fit.beta if fit is not None else np.zeros(len(c.snapshot["cand"]))
            lse = z.max() + math.log(np.exp(z - z.max()).sum())
            row[name] = [float(sum(z[idx[ch.cls]] - lse for ch in ho)), len(ho)]
        per[c.name] = row
    out = {}
    for name in fits:
        tot = sum(v[name][0] for v in per.values())
        n = sum(v[name][1] for v in per.values())
        out[name] = tot / n if n else None
    out["n_choices"] = sum(len(held_out(c)) for c in clusters)
    out["per_cluster"] = per
    return out


def fit_training(clusters: list[Cluster], specs: dict[str, list[str]], tick=None) -> dict[str, fitting.Fit | None]:
    train = [c.training() for c in clusters]
    fits = {}
    for name, feats in specs.items():
        fits[name] = parts.fit_choice(train, feats)
        if tick:
            tick(name)
    fits["uniform"] = None
    return fits


# ---- crossing the horizon ----

def simulate_crossing(clusters: list[Cluster], model: parts.Model, rng: np.random.Generator, n: int, tick=None) -> dict:
    """Per (cluster, class at the split): the share of ``n`` simulated futures in which its sinew reaches
    the horizon. Each future replays the held-out units' problem kinds and number of class choices."""
    out = {}
    for c in clusters:
        s = c.snapshot
        if s is None or not math.isfinite(model.horizon):
            continue
        by_cp: dict[int, list] = {}
        for ch in c.choices:
            if ch.cp >= c.split_cp:
                by_cp.setdefault(ch.cp, []).append(ch)
        crossed = Counter()
        for _ in range(n):
            if tick:
                tick(c.name.rsplit("/", 1)[-1])
            st = {k: {"mass": s["feats"]["mass"][i], "size": s["feats"]["size"][i], "sinew": s["feats"]["sinew"][i]}
                  for i, k in enumerate(s["cand"])}
            for cp, group in sorted(by_cp.items()):
                taken = set()
                for ch in group:
                    pb = fitting.predict_logit(model.birth, np.array([{"one": 1.0, "mutative": float(ch.mutative),
                                                                         "stage": ch.stage}[t] for t in model.birth.names]))
                    if rng.random() < pb or not (set(st) - taken):
                        continue
                    cand = [k for k in st if k not in taken]
                    home = c.edits_at.get(cp, {})
                    X = np.column_stack([transform(f, np.array([home.get(k, 0) if f == "home" else st[k].get(f, 0.0)
                                                                for k in cand], float))
                                         for f in model.choice.names])
                    z = X @ model.choice.beta
                    p = np.exp(z - z.max())
                    k = cand[rng.choice(len(cand), p=p / p.sum())]
                    taken.add(k)
                    fo = False
                    if model.forcing is not None:
                        f = st[k]
                        row = {"one": 1.0, "sinew": math.log1p(f["sinew"]), "mass": math.log1p(f["mass"]),
                               "size": math.log1p(f["size"]), "mutative": float(ch.mutative), "stage": ch.stage}
                        fo = rng.random() < fitting.predict_logit(model.forcing, np.array([row[t] for t in model.forcing.names]))
                    pool = model.gains[bool(fo)] or [0]
                    st[k]["mass"] += 1
                    st[k]["sinew"] = max(0.0, st[k]["sinew"] + pool[rng.integers(len(pool))])
            for k, v in st.items():
                if v["sinew"] >= model.horizon:
                    crossed[k] += 1
        for k in s["cand"]:
            out[(c.name, k)] = crossed[k] / n
    return out


def auc(scores: list[float], labels: list[bool]) -> float | None:
    """The probability a crossing class scores above a non-crossing one (ties count half)."""
    pos = [s for s, l in zip(scores, labels) if l]
    neg = [s for s, l in zip(scores, labels) if not l]
    if not pos or not neg:
        return None
    from scipy.stats import rankdata
    r = rankdata(pos + neg)
    return float((r[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))


def crossing_labels(clusters: list[Cluster], h: float) -> dict:
    """Per (cluster, class evolving at the split and below the horizon there): whether its sinew
    reached the horizon by the end. Evolving is read before the split only, so nothing from the
    held-out part decides which classes are forecast."""
    out = {}
    for c in clusters:
        s = c.snapshot
        if s is None or not math.isfinite(h):
            continue
        ev = c.evolving(before=c.split_cp)
        for i, k in enumerate(s["cand"]):
            if k in ev and s["feats"]["sinew"][i] < h:
                out[(c.name, k)] = c.sinew_end.get(k, 0) >= h
    return out


def score_crossing(clusters: list[Cluster], model: parts.Model | None, rng, n_sims: int, tick=None) -> dict:
    if model is None or not math.isfinite(model.horizon):
        return {"note": "no finite horizon: sinew does not raise forcing in the training part"}
    if not crossing_labels(clusters, model.horizon):
        return {"note": "no class evolving at the split and below the horizon", "horizon": model.horizon}
    labels = crossing_labels(clusters, model.horizon)
    keys = list(labels)
    y = [labels[k] for k in keys]
    out = {"horizon": model.horizon, "classes": len(keys), "crossing": int(sum(y))}
    sim = simulate_crossing(clusters, model, rng, n_sims, tick)
    out["forces"] = auc([sim.get(k, 0.0) for k in keys], y)
    out["scores"] = []                      # per class: chain, label and every score, for intervals
    feats = {}
    for c in clusters:
        if c.snapshot is None:
            continue
        for i, k in enumerate(c.snapshot["cand"]):
            feats[(c.name, k)] = {f: float(v[i]) for f, v in c.snapshot["feats"].items()}
    for m in ["size"] + METRICS:
        out[m if m != "size" else "size alone"] = auc([feats[k].get(m, 0.0) for k in keys], y)
    for k, lab in zip(keys, y):
        out["scores"].append({"cluster": k[0], "class": k[1], "crossed": lab, "forces": sim.get(k, 0.0),
                              **{(m if m != "size" else "size alone"): feats[k].get(m, 0.0) for m in ["size"] + METRICS}})
    return out


def where_draw(per: dict, names: list[str]) -> dict[str, float | None]:
    """Mean held-out log probability per model over the chains given (a resample may repeat a chain)."""
    out = {}
    for m in {k for v in per.values() for k in v}:
        tot = sum(per[c][m][0] for c in names if c in per)
        n = sum(per[c][m][1] for c in names if c in per)
        out[m] = tot / n if n else None
    return out


def crossing_draw(scores: list[dict], names: list[str]) -> dict[str, float | None]:
    """AUC per score over the classes of the chains given (a resample repeats a chain's classes)."""
    by: dict[str, list[dict]] = {}
    for s in scores:
        by.setdefault(s["cluster"], []).append(s)
    rows = [s for c in names for s in by.get(c, [])]
    if not rows:
        return {}
    y = [s["crossed"] for s in rows]
    return {k: auc([s[k] for s in rows], y) for k in rows[0] if k not in ("cluster", "class", "crossed")}


# ---- S3: forces first, shape follows ----

def cross_lag(clusters: list[Cluster]) -> dict:
    """Standardised coefficients of cross-lagged regressions over classes alive at the split and at the
    end: shape(end) ~ forces(split) + shape(split) against forces(end) ~ shape(split) + forces(split),
    and the same with size in place of shape (D1: does size follow the forces?). Forces:
    log(1 + mass) + log(1 + sinew); shape: log(1 + long + stuck + junctions + outliers); size:
    log(1 + size)."""
    rows = []
    shape = lambda F, ii: math.log1p(sum(F[x][ii] for x in ("s1_long", "s2_stuck", "s3_junctions", "s4_outliers")))
    force = lambda F, ii: math.log1p(F["mass"][ii]) + math.log1p(F["sinew"][ii])
    for c in clusters:
        s = c.snapshot
        if s is None or not c.choices:
            continue
        last = max(x.cp for x in c.choices)
        end = [ch for ch in c.choices if ch.cp == last]
        e = end[0]
        idx_end = {k: i for i, k in enumerate(e.cand)}
        for i, k in enumerate(s["cand"]):
            if k not in idx_end:
                continue
            j = idx_end[k]
            rows.append((force(s["feats"], i), shape(s["feats"], i), math.log1p(s["feats"]["size"][i]),
                         force(e.feats, j), shape(e.feats, j), math.log1p(e.feats["size"][j])))
    if len(rows) < 10:
        return {"note": "too few classes alive at the split and the end", "classes": len(rows)}
    A = np.array(rows)
    A = (A - A.mean(0)) / np.where(A.std(0) > 0, A.std(0), 1)
    f0, s0, z0, f1, s1, z1 = A.T
    one = np.ones(len(f0))
    beta = lambda y, x, ctrl: float(np.linalg.lstsq(np.column_stack([x, ctrl, one]), y, rcond=None)[0][0])
    fs, sf = beta(s1, f0, s0), beta(f1, s0, f0)
    fz, zf = beta(z1, f0, z0), beta(f1, z0, f0)
    return {"classes": len(rows), "forces_to_shape": fs, "shape_to_forces": sf, "difference": fs - sf,
            "forces_to_size": fz, "size_to_forces": zf, "size difference": fz - zf}
