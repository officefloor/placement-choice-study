"""Power at the confirmatory design (PLAN.md §8.1, phase 3), by simulation from exploration fits.

Each arm's forces are taken from a fitted exploration data set (``results/model/<dataset>/fits.json``);
synthetic data sets are drawn at the confirmatory design (chains per arm, checkpoints per chain), the
paper A tests run on each, and power is the share that pass. Intervals here are the cluster-robust
ones (the bootstrap is too slow to repeat hundreds of times); H4 is read from a short bootstrap.

    python -m placement_choice.model.power --from DATASET [--chains 10] [--checkpoints 250] [--replications 100]
"""

from __future__ import annotations

import argparse
import json
import math
import tempfile
from pathlib import Path

import numpy as np

from .. import manifest, paths, registry
from . import parts
from .data import load_cluster
from .synth import Truth, dataset

OUT = paths.RESULTS / "power"


def truth_from(fits: dict, arm: str, checkpoints: int, handlers: int, start: int) -> Truth:
    f = fits[arm]
    term = lambda part, name, default: next((t["estimate"] for t in (f.get(part) or []) if t["term"] == name), default)
    clip = lambda v, lim=6.0: float(max(-lim, min(lim, v)))
    t = Truth(
        birth={k: clip(term("birth", k, 0.0)) for k in ("one", "mutative", "stage")},
        choice={k: clip(term("choice", k, 0.0)) for k in ("mass", "size", "handler", "home", "sinew")},
        forcing={k: clip(term("forcing", k, 0.0)) for k in ("one", "sinew", "mass", "size", "mutative", "stage")},
        gain_forced=float(f["loop"]["gain_forced"] or 0.0), gain_chosen=float(f["loop"]["gain_chosen"] or 0.0),
        start_classes=start, handlers=handlers, checkpoints=checkpoints)
    return t


def one(truths: dict[str, Truth], chains: int, seed: int, settings: dict) -> dict:
    A, B = list(truths)
    with tempfile.TemporaryDirectory(prefix="power_") as d:
        root = dataset(Path(d), truths, chains, seed)
        arms = {a: [load_cluster(p, a) for p in sorted(root.glob(f"{a}-chain*"))] for a in truths}
    out = {}
    bf = parts.fit_birth_arms(arms[A], arms[B])
    i = bf.names.index("arm")
    out["H1"] = bf.beta[i] + bf.crit * bf.se[i] < 0
    ca, cb = (parts.fit_choice(arms[a], ["mass", "size", "handler", "home", "sinew"]) for a in (A, B))
    if ca and cb and "size" in ca.names and "size" in cb.names:
        da = ca.coef("size") - cb.coef("size")
        se = math.hypot(ca.se[ca.names.index("size")], cb.se[cb.names.index("size")])
        out["H2"] = da - min(ca.crit, cb.crit) * se > 0
    fa, fb = parts.fit_forcing(arms[A]), parts.fit_forcing(arms[B])
    if fa and fb and "sinew" in fa.names and "sinew" in fb.names:
        sa, sb = fa.se[fa.names.index("sinew")], fb.se[fb.names.index("sinew")]
        pos = fa.coef("sinew") - fa.crit * sa > 0 and fb.coef("sinew") - fb.crit * sb > 0
        diff, se = fa.coef("sinew") - fb.coef("sinew"), math.hypot(sa, sb)
        m = float(settings["equivalence_margin"])
        out["H3"] = pos and -m < diff - 1.645 * se and diff + 1.645 * se < m
    both = arms[A] + arms[B]
    h = parts.horizon(parts.fit_forcing(both), both, float(settings["horizon_share"]))
    rng = np.random.default_rng(seed)
    ratios = []
    for _ in range(50):
        ra = [arms[A][j] for j in rng.integers(len(arms[A]), size=len(arms[A]))]
        rb = [arms[B][j] for j in rng.integers(len(arms[B]), size=len(arms[B]))]
        pa, pb = parts.past_horizon(ra, h)["share"], parts.past_horizon(rb, h)["share"]
        if pa is not None and pb:
            ratios.append(pa / pb)
    out["H4"] = bool(ratios) and float(np.quantile(ratios, 0.025)) > 1
    return out


def run(source: str, chains: int, checkpoints: int, replications: int, handlers: int, start: int) -> Path:
    reg = registry.load()
    settings = registry.model(reg)
    ds = registry.dataset(reg, source)
    fits = json.loads((paths.RESULTS / "model" / source / "fits.json").read_text())
    arms = [s["arm"] for s in ds["sources"]]
    truths = {a: truth_from(fits, a, checkpoints, handlers, start) for a in dict.fromkeys(arms)}
    seed = int(settings["seed"])
    reps = [one(truths, chains, seed + r, settings) for r in range(replications)]
    power = {h: (float(np.mean([r[h] for r in reps if h in r])) if any(h in r for r in reps) else None)
             for h in ("H1", "H2", "H3", "H4")}
    out = OUT / source
    out.mkdir(parents=True, exist_ok=True)
    res = {"source": source, "design": {"chains per arm": chains, "checkpoints": checkpoints, "handlers": handlers,
                                        "start classes": start}, "replications": replications, "power": power,
           "truths": {a: t.__dict__ for a, t in truths.items()}}
    (out / "power.json").write_text(json.dumps(res, indent=1) + "\n")
    L = [f"# Power at the confirmatory design, from {source}", "",
         f"{replications} synthetic data sets of {chains} chains an arm, {checkpoints} checkpoints each, drawn from the "
         f"forces fitted on {source}. Generated by `python -m placement_choice.model.power`.", "",
         "| Hypothesis | Power |", "|---|---|"] + [f"| {h} | {'not estimable' if p is None else f'{p:.2f}'} |" for h, p in power.items()]
    (out / "POWER.md").write_text("\n".join(L) + "\n")
    manifest.write(out, "power", inputs={"fits": paths.RESULTS / "model" / source / "fits.json"}, seeds={"power": seed},
                   settings={**settings, **res["design"], "replications": replications})
    return out


def run_histories(source: str, sizes: list[int], replications: int, inner: int = 200) -> Path:
    """Power for paper B at the confirming samples' sizes, by resampling the exploratory repositories
    (phase 2's data, results/model/<source>/forecast.json and its measured tables): for each size, draw
    that many repositories with replacement, read S2 and H12 on their held-out scores with an interval
    from ``inner`` resamples, and H11's slope from a refit of the forcing logit. The forecast models
    are not refitted per draw (their scores are the exploration's): this is the power of the reading,
    given the fit."""
    from . import forecast
    from .analyse import interval
    from .data import load_dataset
    reg = registry.load()
    settings = registry.model(reg)
    ds = registry.dataset(reg, source)
    fc = json.loads((paths.RESULTS / "model" / source / "forecast.json").read_text())["history"]
    per, scores = fc["where_per_cluster"], fc["crossing"].get("scores", [])
    best_w, best_a = fc.get("best metric (where)"), fc.get("best metric (crossing)")
    margin = float(settings["forecast_margin"])
    clusters = {c.name: c for c in load_dataset(ds, settings, None, int(settings["seed"])).get("history", [])}
    names = sorted(set(per) & set(clusters))
    rng = np.random.default_rng(int(settings["seed"]))

    def readings(pick: list[str]) -> dict:
        w_draws, a_size, a_hot, a_best, gain = [], [], [], [], []
        for _ in range(inner):
            sub = [pick[i] for i in rng.integers(len(pick), size=len(pick))]
            w = forecast.where_draw(per, sub)
            c = forecast.crossing_draw(scores, sub)
            if w.get("forces") is not None and best_w and w.get(best_w) is not None:
                w_draws.append(w["forces"] - w[best_w])
                gain.append(w["forces + metrics"] - w["forces"])
            if c.get("forces") is not None:
                if c.get("size alone") is not None:
                    a_size.append(c["forces"] - c["size alone"])
                if c.get("changes") is not None:
                    a_hot.append(c["forces"] - c["changes"])
                if best_a and c.get(best_a) is not None:
                    a_best.append(c["forces"] - c[best_a])
        lo = lambda xs: interval(xs)[0]
        hi = lambda xs: interval(xs)[1]
        s2 = all(v is not None for v in (lo(w_draws), hi(gain), lo(a_best))) and lo(w_draws) > 0 and hi(gain) < margin \
            and lo(a_best) > 0
        h12 = lo(a_size) is not None and lo(a_hot) is not None and lo(a_size) > 0 and lo(a_hot) > 0
        fo = parts.fit_forcing([clusters[n] for n in pick])
        h11 = fo is not None and "sinew" in fo.names and fo.coef("sinew") - fo.crit * fo.se[fo.names.index("sinew")] > 0
        return {"S2": s2, "H12": h12, "H11": h11}

    res = {}
    for n in sizes:
        reps = []
        for _ in range(replications):
            pick = [names[i] for i in rng.integers(len(names), size=n)]
            reps.append(readings(pick))
        res[n] = {h: float(np.mean([r[h] for r in reps])) for h in ("S2", "H12", "H11")}
    out = OUT / source
    out.mkdir(parents=True, exist_ok=True)
    (out / "power.json").write_text(json.dumps({"source": source, "repositories available": len(names), "sizes": res,
                                                "replications": replications, "inner": inner}, indent=1) + "\n")
    L = [f"# Power for paper B, from {source}", "",
         f"Resampling the {len(names)} exploratory repositories to each confirming size, {replications} times; S2 and H12 "
         f"read on their held-out scores with {inner} inner resamples, H11 from a refit of the forcing logit. Generated by "
         "`python -m placement_choice.model.power --histories`.", "",
         "| Repositories | S2 | H12 | H11 |", "|---|---|---|---|"]
    L += [f"| {n} | {v['S2']:.2f} | {v['H12']:.2f} | {v['H11']:.2f} |" for n, v in res.items()]
    (out / "POWER.md").write_text("\n".join(L) + "\n")
    manifest.write(out, "power (histories)", inputs={"forecast": paths.RESULTS / "model" / source / "forecast.json"},
                   seeds={"power": int(settings["seed"])}, settings={"sizes": sizes, "replications": replications})
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="source", required=True)
    ap.add_argument("--histories", action="store_true", help="paper B: resample the exploratory repositories")
    ap.add_argument("--sizes", type=int, nargs="+", default=[100, 200, 300],
                    help="--histories: repositories per confirming sample")
    ap.add_argument("--chains", type=int, default=10)
    ap.add_argument("--checkpoints", type=int, default=250)
    ap.add_argument("--replications", type=int, default=100)
    ap.add_argument("--handlers", type=int, default=20, help="handler classes at the start (ui: many endpoints)")
    ap.add_argument("--start", type=int, default=40, help="classes at the start")
    a = ap.parse_args()
    if a.histories:
        out = run_histories(a.source, a.sizes, a.replications)
    else:
        out = run(a.source, a.chains, a.checkpoints, a.replications, a.handlers, a.start)
    print((out / "POWER.md").read_text())


if __name__ == "__main__":
    main()
