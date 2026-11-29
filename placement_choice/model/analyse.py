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
from .data import FORCES, SHAPE, Cluster, arms_of, load_dataset, load_relevance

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
    return out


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
            row("H6", f"additive into handlers, first half [{a}]", f"handler share early [{a}]", "describe", None, "secondary")
            row("H6", f"additive into handlers, second half [{a}]", f"handler share late [{a}]", "describe", None, "secondary")
            row("H7", f"the loop: sinew gained, forced minus chosen [{a}]", f"loop gain forced − chosen [{a}]",
                "above", 0.0, "secondary")
        row("S1", f"amount of new code per problem, {A} over {B}", "S1 amount ratio", "describe", None, "secondary",
            note="inside 0.8 to 1.25 for 'same amount'")
        row("S1", f"top-3 concentration, {A} over {B}", "S1 concentration ratio", "describe", None, "secondary",
            note="outside 0.8 to 1.25 for 'different place'")
    else:
        row("H11/H13", "sinew forces in histories: sinew slope", "sinew slope [history]", "above", 0.0, "secondary")
        row("—", "loop: sinew gained, forced minus chosen", "loop gain forced − chosen [history]", "above", 0.0, "secondary")
    holm(rows, "paper A")
    return rows


def holm(rows: list[dict], family: str, alpha: float = 0.05) -> None:
    """Holm's step-down over the family's p-values (H3's two slopes count once, by the larger p)."""
    fam = [r for r in rows if r["family"] == family and r["p"] is not None]
    if not fam:
        return
    order = sorted(fam, key=lambda r: r["p"])
    m = len(order)
    stop = False
    for i, r in enumerate(order):
        thr = alpha / (m - i)
        r["holm_threshold"] = thr
        if stop or r["p"] > thr:
            stop = True
            r["holm"] = "not rejected"
        else:
            r["holm"] = "rejected"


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


def forecasts(ds: dict, arms: dict[str, list[Cluster]], settings: dict, seed: int) -> dict:
    rng = np.random.default_rng(seed)
    share = float(settings["horizon_share"])
    out = {}
    for a, cl in arms.items():
        train = [c.training() for c in cl]
        specs = forecast.model_specs(forces_for(ds, cl))
        fits = forecast.fit_training(cl, specs)
        where = forecast.score_where(cl, fits)
        model = parts.build(train, forces_for(ds, cl), share)
        cross = forecast.score_crossing(cl, model, rng, int(settings.get("simulations", 200)) // 4 or 10)
        best_metric = max((v for k, v in where.items() if k in forecast.METRICS + ["metrics"] and v is not None),
                          default=None)
        out[a] = {"where": where, "crossing": cross, "s3": forecast.cross_lag(cl),
                  "forces minus best metric": (where["forces"] - best_metric) if where.get("forces") is not None
                  and best_metric is not None else None,
                  "metrics' gain over forces": (where["forces + metrics"] - where["forces"])
                  if where.get("forces + metrics") is not None and where.get("forces") is not None else None,
                  "margin": settings.get("forecast_margin")}
    return out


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
    L += ["## Not read here", "", "- H10 (black holes fill their encapsulation and add link weight faster): the encapsulation "
          "and link-weight measures are not built in this pipeline yet.", "- H14 (planets per handler): needs at least "
          "10 handlers an arm; read on the ui runs.", ""]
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
    fc = {} if skip_forecast else forecasts(ds, arms, settings, seed + 2)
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
