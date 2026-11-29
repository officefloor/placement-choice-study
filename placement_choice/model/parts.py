"""The four parts of the model (PLAN.md §4), the event horizon, black holes and the simulation check.

1. Birth: does a class choice open a new class? Binary logit on the problem kind and the stage.
2. Choice: which existing class? Conditional logit on the forces.
3. Forcing: is a placement into an existing class forced? Binary logit on lagged sinew, mass, size,
   the problem kind and the stage.
4. The loop: sinew gained per forced class choice and per chosen one; the event horizon is the sinew
   at which the fitted forcing curve reaches ``horizon_share`` (D2), the other terms at their means.
5. Simulation: each chain replayed with births, choices, forcing and sinew gains drawn from the fit.
"""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass

import numpy as np

from . import fitting
from .data import Cluster, choice_matrix, transform, usable

BIRTH_TERMS = ["one", "mutative", "stage"]
FORCING_TERMS = ["one", "sinew", "mass", "size", "mutative", "stage"]


def _choices(clusters: list[Cluster]):
    return [(c, ch) for c in clusters for ch in c.choices]


# ---- 1. birth ----

def birth_rows(clusters: list[Cluster], arm_of=None):
    X, y, cl = [], [], []
    for c, ch in _choices(clusters):
        row = [1.0, float(ch.mutative), ch.stage]
        if arm_of is not None:
            row.append(float(arm_of(c)))
        X.append(row)
        y.append(float(ch.born))
        cl.append(c.name)
    return np.array(X), np.array(y), np.array(cl, dtype=object)


def fit_birth(clusters: list[Cluster]) -> fitting.Fit:
    X, y, cl = birth_rows(clusters)
    return _logit_dropping(X, y, cl, list(BIRTH_TERMS))


def fit_birth_arms(a: list[Cluster], b: list[Cluster]) -> fitting.Fit:
    """Both arms in one logit with an indicator of the first arm: its coefficient is H1's log odds ratio."""
    names = {c.name for c in a}
    X, y, cl = birth_rows(a + b, arm_of=lambda c: c.name in names)
    return _logit_dropping(X, y, cl, BIRTH_TERMS + ["arm"])


def _logit_dropping(X, y, cl, names):
    """A logit without the terms that do not vary (a stream with no mutative problem, say)."""
    keep = [j for j in range(X.shape[1]) if names[j] == "one" or np.ptp(X[:, j]) > 0]
    return fitting.logit(X[:, keep], y, cl, [names[j] for j in keep])


def birth_rate(clusters: list[Cluster]) -> dict:
    out = {}
    for kind in (False, True):
        xs = [ch.born for _, ch in _choices(clusters) if ch.mutative == kind]
        out["mutative" if kind else "additive"] = (sum(xs) / len(xs)) if xs else None
    xs = [ch.born for _, ch in _choices(clusters)]
    out["all"] = sum(xs) / len(xs) if xs else None
    return out


# ---- 2. choice ----

def fit_choice(clusters: list[Cluster], features: list[str], where=None) -> fitting.Fit | None:
    X, g, y, cl = choice_matrix(clusters, features, where)
    if len(g) == 0:
        return None
    keep = usable(X, g, features)
    if not keep:
        return None
    return fitting.clogit(X[:, keep], g, y, cl, [features[j] for j in keep])


# ---- 3. forcing ----

def forcing_rows(clusters: list[Cluster]):
    X, y, cl = [], [], []
    for c, ch in _choices(clusters):
        if ch.born:
            continue
        i = ch.chosen_index
        f = {k: float(v[i]) for k, v in ch.feats.items()}
        X.append([1.0, math.log1p(f["sinew"]), math.log1p(f["mass"]), math.log1p(f["size"]), float(ch.mutative), ch.stage])
        y.append(float(ch.forced))
        cl.append(c.name)
    return np.array(X).reshape(-1, len(FORCING_TERMS)), np.array(y), np.array(cl, dtype=object)


def fit_forcing(clusters: list[Cluster]) -> fitting.Fit | None:
    X, y, cl = forcing_rows(clusters)
    if len(y) == 0 or y.min() == y.max():
        return None
    return _logit_dropping(X, y, cl, list(FORCING_TERMS))


# ---- 4. the loop and the horizon ----

def loop(clusters: list[Cluster]) -> dict:
    forced = [ch.dsinew for _, ch in _choices(clusters) if not ch.born and ch.forced]
    chosen = [ch.dsinew for _, ch in _choices(clusters) if not ch.born and not ch.forced]
    m = lambda xs: (sum(xs) / len(xs)) if xs else None
    return {"gain_forced": m(forced), "gain_chosen": m(chosen), "n_forced": len(forced), "n_chosen": len(chosen),
            "gains_forced": forced, "gains_chosen": chosen}


def horizon(fit: fitting.Fit | None, clusters: list[Cluster], share: float) -> float:
    """The sinew at which the fitted share forced reaches ``share``, the other terms at their means over
    the placements into existing classes; infinite where sinew does not raise forcing."""
    if fit is None or "sinew" not in fit.names or fit.coef("sinew") <= 0:
        return math.inf
    X, _, _ = forcing_rows(clusters)
    mean = dict(zip(FORCING_TERMS, X.mean(0)))
    rest = sum(fit.coef(n) * mean[n] for n in fit.names if n != "sinew")
    z = math.log(share / (1 - share))
    return math.exp((z - rest) / fit.coef("sinew")) - 1


def past_horizon(clusters: list[Cluster], h: float) -> dict:
    """Per chain, the classes that received new lines, and those whose sinew reached the horizon."""
    per = []
    for c in clusters:
        receiving = {ch.cls for ch in c.choices}
        past = {k for k in receiving if c.sinew_end.get(k, 0) >= h}
        per.append({"chain": c.name, "receiving": len(receiving), "past": len(past),
                    "share": len(past) / len(receiving) if receiving else 0.0})
    tot_r = sum(p["receiving"] for p in per)
    return {"per_chain": per, "share": (sum(p["past"] for p in per) / tot_r) if tot_r else None,
            "per_chain_mean": float(np.mean([p["past"] for p in per])) if per else None}


# ---- concentration ----

def concentration(seq: list[str]) -> dict:
    """Over a chain's class choices: the effective number of classes (1 / Σ share²) and the share of
    the top three."""
    if not seq:
        return {"effective": None, "top3": None}
    c = Counter(seq)
    n = len(seq)
    return {"effective": 1 / sum((v / n) ** 2 for v in c.values()), "top3": sum(v for _, v in c.most_common(3)) / n}


def observed_summary(clusters: list[Cluster], h: float) -> dict:
    eff, top3, born, forced, past = [], [], [], [], []
    for c in clusters:
        seq = [ch.cls for ch in c.choices]
        k = concentration(seq)
        eff.append(k["effective"])
        top3.append(k["top3"])
        born.append(np.mean([ch.born for ch in c.choices]))
        ex = [ch.forced for ch in c.choices if not ch.born]
        forced.append(np.mean(ex) if ex else 0.0)
        past.append(sum(1 for k_ in {ch.cls for ch in c.choices} if c.sinew_end.get(k_, 0) >= h))
    return {"effective": float(np.mean(eff)), "top3": float(np.mean(top3)), "births": float(np.mean(born)),
            "forced": float(np.mean(forced)), "past_horizon": float(np.mean(past))}


# ---- 5. simulation ----

@dataclass
class Model:
    birth: fitting.Fit
    choice: fitting.Fit
    forcing: fitting.Fit | None
    gains: dict                     # {True: [...], False: [...]}
    horizon: float


SIM_FEATURES = ["mass", "size", "handler", "home", "sinew"]


def simulate(clusters: list[Cluster], m: Model, rng: np.random.Generator, birth: fitting.Fit | None = None,
             loop_on: bool = True) -> dict:
    """Replay every chain: its real checkpoints, problem kinds and number of class choices per
    checkpoint; births, choices, forcing and sinew gains drawn from the model. Size and handler are the
    class's at the chain's start (a born class starts at 0); mass, sinew and home evolve."""
    birth = birth or m.birth
    eff, top3, born_share, forced_share, past = [], [], [], [], []
    names = m.choice.names
    for c in clusters:
        cls = {n: {"mass": 0.0, "size": s["size"], "handler": float(s["handler"]), "sinew": 0.0}
               for n, s in c.start.items()}
        placed_by: dict[int, Counter] = {}
        seq, fl, nb = [], [], 0
        by_cp: dict[int, list] = {}
        for ch in c.choices:
            by_cp.setdefault(ch.cp, []).append(ch)
        for cp, group in sorted(by_cp.items()):
            mutates = [int(x) for x in str(c.units.get(cp, {}).get("mutates") or "").split()]
            home = Counter()
            for mu in mutates:
                home.update(placed_by.get(mu, {}))
            taken, updates = set(), []
            for ch in group:
                xb = np.array([1.0, float(ch.mutative), ch.stage])
                pb = fitting.predict_logit(birth, xb[[["one", "mutative", "stage"].index(n) for n in birth.names]])
                if rng.random() < pb or not (set(cls) - taken):
                    nb += 1
                    k = f"+new{nb}"
                    cls[k] = {"mass": 0.0, "size": 0.0, "handler": 0.0, "sinew": 0.0}
                    is_born = True
                else:
                    cand = [n for n in cls if n not in taken]
                    F = {"mass": [cls[n]["mass"] for n in cand], "size": [cls[n]["size"] for n in cand],
                         "handler": [cls[n]["handler"] for n in cand],
                         "home": [home.get(n, 0) if ch.mutative else 0 for n in cand],
                         "sinew": [cls[n]["sinew"] if loop_on else 0.0 for n in cand]}
                    X = np.column_stack([transform(f, np.array(F[f], float)) for f in names])
                    z = X @ m.choice.beta
                    p = np.exp(z - z.max())
                    k = cand[rng.choice(len(cand), p=p / p.sum())]
                    is_born = False
                taken.add(k)
                seq.append(k)
                fo = False
                if not is_born and m.forcing is not None:
                    f = cls[k]
                    row = {"one": 1.0, "sinew": math.log1p(f["sinew"]) if loop_on else 0.0, "mass": math.log1p(f["mass"]),
                           "size": math.log1p(f["size"]), "mutative": float(ch.mutative), "stage": ch.stage}
                    fo = rng.random() < fitting.predict_logit(m.forcing, np.array([row[n] for n in m.forcing.names]))
                if not is_born:
                    fl.append(fo)
                pool = m.gains[bool(fo)] or [0]
                updates.append((k, pool[rng.integers(len(pool))]))
                born_share.append(is_born)
            for k, gain in updates:
                cls[k]["mass"] += 1
                cls[k]["sinew"] += gain
                placed_by.setdefault(cp, Counter())[k] += 1
        con = concentration(seq)
        eff.append(con["effective"])
        top3.append(con["top3"])
        forced_share.append(np.mean(fl) if fl else 0.0)
        past.append(sum(1 for k in set(seq) if cls[k]["sinew"] >= m.horizon))
    return {"effective": float(np.mean(eff)), "top3": float(np.mean(top3)), "births": float(np.mean(born_share)),
            "forced": float(np.mean(forced_share)), "past_horizon": float(np.mean(past))}


def simulate_many(clusters, m, rng, n: int, **kw) -> dict:
    runs = [simulate(clusters, m, rng, **kw) for _ in range(n)]
    out = {}
    for k in runs[0]:
        xs = np.array([r[k] for r in runs])
        out[k] = {"mean": float(xs.mean()), "lo": float(np.quantile(xs, 0.025)), "hi": float(np.quantile(xs, 0.975))}
    return out


def build(clusters: list[Cluster], features: list[str], share: float) -> Model | None:
    """The whole model on one arm, for the simulation (the choice on the features it can evolve)."""
    birth = fit_birth(clusters)
    choice = fit_choice(clusters, [f for f in features if f in SIM_FEATURES])
    if choice is None:
        return None
    forcing = fit_forcing(clusters)
    lp = loop(clusters)
    return Model(birth, choice, forcing, {True: lp["gains_forced"], False: lp["gains_chosen"]},
                 horizon(forcing, clusters, share))
