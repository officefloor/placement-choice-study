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
from . import forecast, parts
from .data import FORCES, SHAPE, Cluster, arms_of, load_dataset, load_relevance, simple

OUT = paths.RESULTS / "model"
GAIN = "metrics' gain over forces"


# ---------------------------------------------------------------- the point statistics

def forces_for(ds: dict, clusters: list[Cluster]) -> list[str]:
    """The forces the data can carry: no handler in histories (PLAN.md §3), relevance where judged."""
    fs = [f for f in FORCES if not (ds["kind"] == "history" and f == "handler")]
    return fs


def stats(ds: dict, arms: dict[str, list[Cluster]], settings: dict) -> dict[str, float | None]:
    """Every scalar the hypotheses read, from one set of clusters (the data, or a bootstrap draw)."""
    names = arms_of(ds)
    out: dict[str, float | None] = {}
    share = float(settings["horizon_share"])
    fits = {}
    for a in names:
        cl = arms.get(a, [])
        if not cl:
            continue
        ch = parts.fit_choice(cl, forces_for(ds, cl))
        fo = parts.fit_forcing(cl)
        fits[a] = (ch, fo)
        out[f"size weight [{a}]"] = ch.coef("size") if ch and "size" in ch.names else None
        out[f"mass weight [{a}]"] = ch.coef("mass") if ch and "mass" in ch.names else None
        out[f"sinew slope [{a}]"] = fo.coef("sinew") if fo and "sinew" in fo.names else None
        out[f"birth rate [{a}]"] = parts.birth_rate(cl)["all"]
        lp = parts.loop(cl)
        out[f"loop gain forced − chosen [{a}]"] = (lp["gain_forced"] - lp["gain_chosen"]
                                                   if lp["gain_forced"] is not None and lp["gain_chosen"] is not None else None)
        mut = [c for x in cl for c in x.choices if c.mutative]
        out[f"mutative into home [{a}]"] = (np.mean([c.feats["home"][c.chosen_index] > 0 if not c.born else False
                                                     for c in mut]) if mut else None)
        out[f"handler share early [{a}]"], out[f"handler share late [{a}]"] = handler_shares(cl)
        added = [np.mean(list(x.added.values())) for x in cl if x.added]
        out[f"new positions per problem [{a}]"] = float(np.mean(added)) if added else None
        top3 = [parts.concentration([c.cls for c in x.choices])["top3"] for x in cl]
        out[f"top-3 share [{a}]"] = float(np.mean(top3)) if top3 else None
        first, later = handler_first(cl)
        out[f"H6 first problem into its handler [{a}]"], out[f"H6 later problems into their handler [{a}]"] = first, later
        out[f"H6 fall after the first problem [{a}]"] = first - later if first is not None and later is not None else None
        out[f"handlers at the end [{a}]"] = float(np.mean([handlers_at_end(x) for x in cl]))
    horizons = {}
    if len(names) == 2 and all(arms.get(a) for a in names):
        both = arms[names[0]] + arms[names[1]]
        h = parts.horizon(parts.fit_forcing(both), both, share)
        horizons = {a: h for a in names}
    else:
        horizons = {a: parts.horizon(fits[a][1], arms[a], share) for a in fits}
    for a, h in horizons.items():
        g = growth(arms[a], h)
        for k, v in g.items():
            out[f"{k} [{a}]"] = v
        out[f"H10 fill ratio [{a}]"] = (g["fields gained per choice, black holes"] / g["fields gained per choice, others"]
                                        if g["fields gained per choice, black holes"] is not None
                                        and g["fields gained per choice, others"] else None)
        out[f"H10 link-weight ratio [{a}]"] = (g["link weight gained per choice, black holes"]
                                               / g["link weight gained per choice, others"]
                                               if g["link weight gained per choice, black holes"] is not None
                                               and g["link weight gained per choice, others"] else None)
        per = [p["past"] / handlers_at_end(x) for p, x in zip(parts.past_horizon(arms[a], h)["per_chain"], arms[a])
               if handlers_at_end(x)] if math.isfinite(h) else []
        out[f"past horizon per handler [{a}]"] = float(np.mean(per)) if per else None
    if len(names) == 2 and all(arms.get(a) for a in names):
        A, B = names
        bf = parts.fit_birth_arms(arms[A], arms[B])
        out["H1 log odds ratio of birth"] = bf.coef("arm") if "arm" in bf.names else None
        sa, sb = out.get(f"size weight [{A}]"), out.get(f"size weight [{B}]")
        out["H2 size weight difference"] = sa - sb if sa is not None and sb is not None else None
        ga, gb = out.get(f"sinew slope [{A}]"), out.get(f"sinew slope [{B}]")
        out["H3 sinew slope difference"] = ga - gb if ga is not None and gb is not None else None
        both = arms[A] + arms[B]
        h = parts.horizon(parts.fit_forcing(both), both, share)
        out["horizon (both arms)"] = h if math.isfinite(h) else None
        pa, pb = parts.past_horizon(arms[A], h)["share"], parts.past_horizon(arms[B], h)["share"]
        out[f"past horizon share [{A}]"], out[f"past horizon share [{B}]"] = pa, pb
        out["H4 past-horizon ratio"] = (pa / pb) if pa is not None and pb else None
        na, nb = out.get(f"new positions per problem [{A}]"), out.get(f"new positions per problem [{B}]")
        out["S1 amount ratio"] = na / nb if na and nb else None
        ta, tb = out.get(f"top-3 share [{A}]"), out.get(f"top-3 share [{B}]")
        out["S1 concentration ratio"] = ta / tb if ta and tb else None
        qa, qb = out.get(f"past horizon per handler [{A}]"), out.get(f"past horizon per handler [{B}]")
        out["H14 planets per handler ratio"] = qa / qb if qa is not None and qb else None
    return out


def handlers_at_end(c: Cluster) -> int:
    """The handler classes at the chain's last unit."""
    return len(str(c.units.get(c.last, {}).get("handlers") or "").split())


def handler_first(clusters: list[Cluster]) -> tuple[float | None, float | None]:
    """H6, read per handler (PLAN.md §6): for each handler class, the additive problems the relevance
    judge (D5) ties to it, in order; the share whose new lines went into the handler at its first such
    problem, and at the later ones. None where relevance was not judged."""
    first, later = [], []
    for c in clusters:
        by_cp: dict[int, set[str]] = {}
        for ch in c.choices:
            by_cp.setdefault(ch.cp, set()).add(simple(ch.cls))
        seen: dict[str, int] = {}
        for cp in sorted(c.units):
            u = c.units[cp]
            rel = u.get("_relevant")
            if rel is None or u.get("type") == "mutative":
                continue
            for hname in sorted(set(str(u.get("handlers") or "").split()) & set(rel)):
                k = seen.get(hname, 0)
                (first if k == 0 else later).append(hname in by_cp.get(cp, set()))
                seen[hname] = k + 1
    m = lambda xs: float(np.mean(xs)) if xs else None
    return m(first), m(later)


def growth(clusters: list[Cluster], h: float) -> dict[str, float | None]:
    """H10: per receiving class with at least two class choices, the fields its encapsulation gained
    and the link weight it gained, per class choice, from its first choice to the end; the mean over
    black holes (sinew at the end past the horizon h) and over the other receiving classes."""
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
    m = lambda xs: float(np.mean(xs)) if xs else None
    return {"fields gained per choice, black holes": m(acc["black"]["f"]),
            "fields gained per choice, others": m(acc["other"]["f"]),
            "link weight gained per choice, black holes": m(acc["black"]["l"]),
            "link weight gained per choice, others": m(acc["other"]["l"]),
            "black holes with two or more choices": len(acc["black"]["f"])}


def handler_shares(clusters: list[Cluster]) -> tuple[float | None, float | None]:
    """H6 (read per stage): the share of additive class choices that go into an existing handler, in the
    first and the second half of the stream."""
    early, late = [], []
    for x in clusters:
        for c in x.choices:
            if c.mutative:
                continue
            into = (not c.born) and c.feats["handler"][c.chosen_index] > 0
            (late if c.late else early).append(into)
    m = lambda xs: float(np.mean(xs)) if xs else None
    return m(early), m(late)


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


def bootstrap(fn, arms, B: int, seed: int) -> dict[str, list[float]]:
    rng = np.random.default_rng(seed)
    draws: dict[str, list[float]] = {}
    for _ in range(B):
        try:
            s = fn(resample(arms, rng))
        except (np.linalg.LinAlgError, ValueError, ZeroDivisionError):
            continue
        for k, v in s.items():
            if isinstance(v, (int, float)) and v is not None and math.isfinite(v):
                draws.setdefault(k, []).append(float(v))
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

def hypotheses(ds: dict, point: dict, draws: dict, settings: dict, registered: bool) -> list[dict]:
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
        if registered and reading.startswith("would"):
            reading = "supported" if reading == "would pass" else "not supported"
        rows.append({"hypothesis": h, "family": family, "what": label, "statistic": key,
                     "estimate": None if est is None else t(est), "lo": None if lo is None else t(lo),
                     "hi": None if hi is None else t(hi), "p": p, "reading": reading, "note": note})

    if len(names) == 2:
        A, B = names
        row("H1", f"birth: odds of a new class, {A} against {B} (odds ratio)", "H1 log odds ratio of birth",
            "below", 0.0, "paper A", transform=math.exp)
        row("H2", f"pull of size: size weight, {A} minus {B}", "H2 size weight difference", "above", 0.0, "paper A")
        m = float(settings["equivalence_margin"])
        for a in names:
            row("H3", f"sinew forces: sinew slope of forcing [{a}]", f"sinew slope [{a}]", "above", 0.0, "paper A")
        d = draws.get("H3 sinew slope difference", [])
        lo90, hi90 = interval(d, 0.90)
        est = point.get("H3 sinew slope difference")
        within = lo90 is not None and -m < lo90 and hi90 < m
        rows.append({"hypothesis": "H3", "family": "paper A", "what": f"one law: slope difference inside ±{m} (90% interval)",
                     "statistic": "H3 sinew slope difference", "estimate": est, "lo": lo90, "hi": hi90, "p": None,
                     "reading": ("not estimable" if est is None else ("supported" if registered and within else
                                 "not supported" if registered else "would pass" if within else "would not pass")),
                     "note": "equivalence (D7)"})
        row("H4", f"past the horizon: share of receiving classes past it, {A} over {B}", "H4 past-horizon ratio",
            "above", 1.0, "paper A", note="common horizon fitted on both arms (D2)")
        for a in names:
            row("H5", f"mutative new lines go home [{a}]", f"mutative into home [{a}]", "describe", None, "secondary")
            row("H6", f"per handler: its first problem's new lines go into it [{a}]",
                f"H6 first problem into its handler [{a}]", "describe", None, "secondary", note="needs relevance (D5)")
            row("H6", f"per handler: later problems' new lines go into it [{a}]",
                f"H6 later problems into their handler [{a}]", "describe", None, "secondary", note="needs relevance (D5)")
            row("H6", f"per handler: the fall after the first problem [{a}]", f"H6 fall after the first problem [{a}]",
                "above", 0.0, "secondary", note="predicted above 0 in OfficeFloor, about 0 in Spring")
            row("H6", f"additive into handlers, first half of the stream [{a}]", f"handler share early [{a}]",
                "describe", None, "secondary", note="the per-stage reading, beside it")
            row("H6", f"additive into handlers, second half of the stream [{a}]", f"handler share late [{a}]",
                "describe", None, "secondary")
            row("H7", f"the loop: sinew gained, forced minus chosen [{a}]", f"loop gain forced − chosen [{a}]",
                "above", 0.0, "secondary")
        enough = all((point.get(f"handlers at the end [{a}]") or 0) >= 10 for a in names)
        row("H14", f"planets per handler: classes past the horizon per handler, {A} over {B}",
            "H14 planets per handler ratio", "below" if enough else "describe", 1.0, "secondary",
            note="testable where each arm has at least 10 handlers" + ("" if enough else ": not testable here"))
        row("S1", f"amount of new code per problem, {A} over {B}", "S1 amount ratio", "describe", None, "secondary",
            note="inside 0.8 to 1.25 for 'same amount'")
        row("S1", f"top-3 concentration, {A} over {B}", "S1 concentration ratio", "describe", None, "secondary",
            note="outside 0.8 to 1.25 for 'different place'")
    else:
        row("H11/H13", "sinew forces in histories: sinew slope", "sinew slope [history]", "above", 0.0, "secondary")
        row("—", "loop: sinew gained, forced minus chosen", "loop gain forced − chosen [history]", "above", 0.0, "secondary")
    for a in names:
        row("H10", f"black holes fill their encapsulation faster: fields gained per choice, over others' [{a}]",
            f"H10 fill ratio [{a}]", "above", 1.0, "secondary")
        row("H10", f"black holes add link weight faster: link weight gained per choice, over others' [{a}]",
            f"H10 link-weight ratio [{a}]", "above", 1.0, "secondary")
    margin = float(settings.get("forecast_margin", 0.01))
    for a in names:
        row("S2", f"where code goes: forces minus the best metric, log probability per choice [{a}]",
            f"S2 forces minus best metric [{a}]", "above", 0.0, "paper B")
        row("S2", f"adds little: the metrics' gain over the forces [{a}]", f"S2 metrics' gain [{a}]", "below", margin,
            "paper B", note=f"margin {margin} (D8)")
        row("S2", f"crossing the horizon: forces' AUC minus the best metric's [{a}]", f"S2 AUC forces minus best metric [{a}]",
            "above", 0.0, "paper B")
        row("H12", f"forecasting the black hole: forces' AUC minus size alone's [{a}]", f"H12 AUC forces minus size [{a}]",
            "above", 0.0, "paper B")
        row("H12", f"forecasting the black hole: forces' AUC minus the hotspot's [{a}]", f"H12 AUC forces minus hotspot [{a}]",
            "above", 0.0, "paper B")
    holm(rows, "paper A")
    holm(rows, "paper B")
    return rows


def holm(rows: list[dict], family: str, alpha: float = 0.05) -> None:
    """Holm's step-down over the family's hypotheses. A hypothesis read on several rows (H3's two slopes,
    S2's three parts, H12's two baselines, one per arm) counts once, by its largest p: it passes only if
    all its parts do."""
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


# ---------------------------------------------------------------- simulation and H8, H9

def simulation(ds: dict, arms: dict[str, list[Cluster]], settings: dict, seed: int) -> dict:
    rng = np.random.default_rng(seed)
    n = int(settings.get("simulations", 200))
    share = float(settings["horizon_share"])
    names = arms_of(ds)
    models = {a: parts.build(arms[a], forces_for(ds, arms[a]), share) for a in names if arms.get(a)}
    out = {}
    for a in names:
        m = models.get(a)
        if m is None:
            continue
        res = {"observed": parts.observed_summary(arms[a], m.horizon),
               "model": parts.simulate_many(arms[a], m, rng, n),
               "model, no sinew loop": parts.simulate_many(arms[a], m, rng, n, loop_on=False)}
        for b in names:
            if b != a and models.get(b):
                res[f"model, {b}'s birth"] = parts.simulate_many(arms[a], m, rng, n, birth=models[b].birth)
        res["horizon"] = m.horizon if math.isfinite(m.horizon) else None
        res["birth"] = m.birth.table()
        out[a] = res
    return out


def shape_pull(ds: dict, arms: dict[str, list[Cluster]]) -> dict:
    """H9: shape's weight in the choice beside the forces, and the likelihood-ratio statistic for adding
    it (reported both ways; the claim is S2)."""
    out = {}
    for a, cl in arms.items():
        base = parts.fit_choice(cl, forces_for(ds, cl))
        full = parts.fit_choice(cl, forces_for(ds, cl) + SHAPE)
        if base is None or full is None:
            continue
        out[a] = {"forces": base.table(), "forces + shape": full.table(),
                  "lr": 2 * (full.loglik - base.loglik), "df": len(full.names) - len(base.names)}
    return out


def forecasts(ds: dict, arms: dict[str, list[Cluster]], settings: dict, seed: int, B: int) -> tuple[dict, dict, dict]:
    """The forecasts per arm, and the S2 and H12 statistics with their bootstrap draws. The models are
    fitted once on the training parts; the intervals resample chains (or repositories) over their
    held-out scores. The best metric is the one best on the whole data, kept fixed in every draw."""
    rng = np.random.default_rng(seed)
    share = float(settings["horizon_share"])
    out, point, draws = {}, {}, {}
    for a, cl in arms.items():
        train = [c.training() for c in cl]
        specs = forecast.model_specs(forces_for(ds, cl))
        fits = forecast.fit_training(cl, specs)
        where = forecast.score_where(cl, fits)
        model = parts.build(train, forces_for(ds, cl), share)
        cross = forecast.score_crossing(cl, model, rng, int(settings.get("simulations", 200)) // 4 or 10)
        metric_names = forecast.METRICS + ["metrics"]
        best_where = max((k for k in metric_names if where.get(k) is not None), key=lambda k: where[k], default=None)
        best_auc = max((k for k in forecast.METRICS if cross.get(k) is not None), key=lambda k: cross[k], default=None)

        def stat(w: dict, c: dict) -> dict:
            f = w.get("forces")
            return {
                f"S2 forces minus best metric [{a}]": f - w[best_where] if f is not None and best_where and w.get(best_where) is not None else None,
                f"S2 metrics' gain [{a}]": w["forces + metrics"] - f if f is not None and w.get("forces + metrics") is not None else None,
                f"S2 AUC forces minus best metric [{a}]": c["forces"] - c[best_auc] if c.get("forces") is not None and best_auc and c.get(best_auc) is not None else None,
                f"H12 AUC forces minus size [{a}]": c["forces"] - c["size alone"] if c.get("forces") is not None and c.get("size alone") is not None else None,
                f"H12 AUC forces minus hotspot [{a}]": c["forces"] - c["changes"] if c.get("forces") is not None and c.get("changes") is not None else None,
            }

        names = [c.name for c in cl]
        point.update(stat({k: v for k, v in where.items() if k not in ("per_cluster", "n_choices")},
                          {k: v for k, v in cross.items() if k not in ("scores",)}))
        for _ in range(B):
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
                  GAIN: point.get(f"S2 metrics' gain [{a}]"), "margin": settings.get("forecast_margin")}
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
    L += ["", "Settings (open decisions at their working values): " +
          ", ".join(f"{k} = {v}" for k, v in settings.items()), "", "## Hypotheses", "",
          "| | What | Estimate | 95% interval | p | Reading |", "|---|---|---|---|---|---|"]
    for r in hyp:
        L.append(f"| {r['hypothesis']} | {r['what']} | {fmt(r['estimate'])} | {fmt(r['lo'])} to {fmt(r['hi'])} | "
                 f"{fmt(r['p'], 3)} | {r['reading']}{' (Holm: ' + r['holm'] + ')' if r.get('holm') else ''} |")
    L += ["", "## Each arm's parts", ""]
    for a, f in fits.items():
        L += [f"### {a}", "", f"Birth rate: {fmt(f['birth_rate']['all'])} (additive {fmt(f['birth_rate']['additive'])}, "
              f"mutative {fmt(f['birth_rate']['mutative'])}).", "", "| Part | Term | Estimate | 95% interval |",
              "|---|---|---|---|"]
        for part in ("birth", "choice", "forcing"):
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
                  f"forces: {fmt(v[GAIN], 3)} (margin {v['margin']}).", ""]
            cr = v["crossing"]
            if "note" in cr:
                L.append(f"Crossing the horizon: {cr['note']}.")
            else:
                L.append(f"Crossing the horizon (sinew {fmt(cr['horizon'], 1)}): {cr['crossing']} of {cr['classes']} classes "
                         f"crossed; AUC forces {fmt(cr['forces'])}, size alone {fmt(cr['size alone'])}, hotspot "
                         f"{fmt(cr.get('changes'))}; " + ", ".join(f"{k} {fmt(cr.get(k))}" for k in forecast.METRICS
                                                                 if k != "changes"))
            s3 = v["s3"]
            L += ["", f"S3: {s3}", ""]
    L += ["## How some rows are read", "",
          "- H6 per handler needs the relevance judge (D5): without it those rows are not estimable, and the per-stage "
          "rows stand beside them.",
          "- H10's black holes are the receiving classes whose sinew reached the horizon (common to both arms where "
          "there are two); classes need two or more class choices to have a rate.",
          "- H14 is read only where each arm averages at least 10 handlers at the end (not petclinic: one endpoint).",
          "- S2 and H12: the models are fitted once on the training parts; the intervals resample chains or repositories "
          "over their held-out scores (the fits are not redone in each draw).", ""]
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
    arms = load_dataset(ds, settings, relevance, seed)
    if not arms:
        raise SystemExit(f"{name}: nothing measured (run the measure step first)")
    out = OUT / name
    out.mkdir(parents=True, exist_ok=True)
    counts = {a: {"clusters": len(cl), "choices": sum(len(c.choices) for c in cl),
                  "births": sum(ch.born for c in cl for ch in c.choices),
                  "forced": sum(ch.forced for c in cl for ch in c.choices)} for a, cl in arms.items()}
    point = stats(ds, arms, settings)
    draws = bootstrap(lambda x: stats(ds, x, settings), arms, B, seed)
    fc = {}
    if not skip_forecast:
        fc, fpoint, fdraws = forecasts(ds, arms, settings, seed + 2, B)
        point.update(fpoint)
        draws.update(fdraws)
    hyp = hypotheses(ds, point, draws, settings, registered)
    share = float(settings["horizon_share"])
    fits = {}
    for a, cl in arms.items():
        b, c, f = parts.fit_birth(cl), parts.fit_choice(cl, forces_for(ds, cl)), parts.fit_forcing(cl)
        lp = parts.loop(cl)
        fits[a] = {"birth": b.table(), "choice": c.table() if c else None, "forcing": f.table() if f else None,
                   "birth_rate": parts.birth_rate(cl), "horizon": parts.horizon(f, cl, share),
                   "loop": {k: v for k, v in lp.items() if not k.startswith("gains")},
                   "choice_n": c.n if c else 0, "forcing_n": f.n if f else 0,
                   "converged": {"birth": b.converged, "choice": c.converged if c else None,
                                 "forcing": f.converged if f else None}}
    sim = simulation(ds, arms, settings, seed + 1) if ds["kind"] == "chains" else {}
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
                   settings={**settings, "bootstrap_draws": B, "relevance judged": bool(relevance)},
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
