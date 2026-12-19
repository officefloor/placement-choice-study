"""Power at the confirmatory design (PLAN.md §8.1, phase 3), by simulation from exploration fits.

Each arm's forces are taken from a fitted exploration data set (``results/model/<dataset>/fits.json``);
synthetic data sets are drawn at the confirmatory design (chains per arm, checkpoints per chain), the
paper A tests run on each, and power is the share that pass. Intervals here are the cluster-robust
ones (the bootstrap is too slow to repeat hundreds of times); H4 (by volume) is read from a short
bootstrap. H3's power is reported at each candidate band (D7). The band is **not** chosen by power
(PLAN.md §11 row 17): it is set from how far the horizon may differ between the forms, and the power
at it is a fact about the design, reported whatever it is.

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
from ..progress import Progress
from . import parts
from .data import load_cluster
from .synth import Truth, dataset

OUT = paths.RESULTS / "power"


BANDS = [(0.8, 1.25), (0.67, 1.5)]
POWER_WANTED = 0.8


def truth_from(fits: dict, arm: str, checkpoints: int, start: int) -> Truth:
    f = fits[arm]
    term = lambda part, name, default: next((t["estimate"] for t in (f.get(part) or []) if t["term"] == name), default)
    clip = lambda v, lim=6.0: float(max(-lim, min(lim, v)))
    t = Truth(
        birth={k: clip(term("birth", k, 0.0)) for k in ("one", "mutative", "stage")},
        choice={k: clip(term("choice", k, 0.0)) for k in ("mass", "size", "home", "sinew")},
        forcing={k: clip(term("forcing", k, 0.0)) for k in ("one", "sinew", "mass", "size", "mutative", "stage")},
        gain_forced=float(f["loop"]["gain_forced"] or 0.0), gain_chosen=float(f["loop"]["gain_chosen"] or 0.0),
        start_classes=start, checkpoints=checkpoints)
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
    fa, fb = parts.fit_forcing_within(arms[A]), parts.fit_forcing_within(arms[B])   # H3: within a class
    if fa and fb and "sinew" in fa.names and "sinew" in fb.names:
        ga, gb = fa.coef("sinew"), fb.coef("sinew")
        sa, sb = fa.se[fa.names.index("sinew")], fb.se[fb.names.index("sinew")]
        pos = ga - fa.crit * sa > 0 and gb - fb.crit * sb > 0
        for lo, hi in BANDS:                # the band without dividing (analyse.band_stats), one-sided 5% each
            floor = (ga - lo * gb) - 1.645 * math.hypot(sa, lo * sb) > 0
            ceiling = (hi * gb - ga) - 1.645 * math.hypot(sa, hi * sb) > 0
            out[f"H3 {lo}–{hi}"] = bool(pos and floor and ceiling)
    both = arms[A] + arms[B]
    h = parts.horizon(parts.fit_forcing(both), both, float(settings["horizon_share"]))
    rng = np.random.default_rng(seed)
    diffs = []
    for _ in range(50):
        ra = [arms[A][j] for j in rng.integers(len(arms[A]), size=len(arms[A]))]
        rb = [arms[B][j] for j in rng.integers(len(arms[B]), size=len(arms[B]))]
        pa, pb = parts.past_horizon(ra, h)["volume share"], parts.past_horizon(rb, h)["volume share"]
        if pa is not None and pb is not None:
            diffs.append(pa - pb)
    out["H4"] = bool(diffs) and float(np.quantile(diffs, 0.025)) > 0
    return out


def run(source: str, chains: int, checkpoints: int, replications: int, start: int) -> Path:
    reg = registry.load()
    settings = registry.model(reg)
    ds = registry.dataset(reg, source)
    fits = json.loads((paths.RESULTS / "model" / source / "fits.json").read_text())
    arms = [s["arm"] for s in ds["sources"]]
    truths = {a: truth_from(fits, a, checkpoints, start) for a in dict.fromkeys(arms)}
    seed = int(settings["seed"])
    prog = Progress(f"power from {source}", total=replications, unit="synthetic designs", every=20)
    reps = []
    for r in range(replications):
        reps.append(one(truths, chains, seed + r, settings))
        prog.step()
    prog.done()
    power = {h: (float(np.mean([r[h] for r in reps if h in r])) if any(h in r for r in reps) else None)
             for h in ["H1"] + [f"H3 {lo}–{hi}" for lo, hi in BANDS] + ["H4"]}
    band = [float(x) for x in settings["equivalence_band"]]
    out = OUT / source
    out.mkdir(parents=True, exist_ok=True)
    res = {"source": source, "design": {"chains per arm": chains, "checkpoints": checkpoints, "start classes": start},
           "replications": replications, "power": power, "equivalence band in runs.yaml (D7)": band,
           "truths": {a: t.__dict__ for a, t in truths.items()}}
    (out / "power.json").write_text(json.dumps(res, indent=1) + "\n")
    L = [f"# Power at the confirmatory design, from {source}", "",
         f"{replications} synthetic data sets of {chains} chains an arm, {checkpoints} checkpoints each, drawn from the "
         f"forces fitted on {source}. Generated by `python -m placement_choice.model.power`.", "",
         "| Hypothesis | Power |", "|---|---|"] + [f"| {h} | {'not estimable' if p is None else f'{p:.2f}'} |" for h, p in power.items()]
    L += ["", f"H3's band in runs.yaml is {band[0]} to {band[1]} (D7). It is set from how far the horizon may differ "
          f"between the forms, not from this table; where its power is under {POWER_WANTED}, the paper says H3's \"one "
          "law\" part is underpowered."]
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
    share = float(settings["adds_little_share"])
    clusters = {c.name: c for c in load_dataset(ds, settings, None, int(settings["seed"])).get("history", [])}
    # drawn from every repository measured, as the confirming sample will be (PLAN.md §11 row 30): a short
    # history has no held-out scores (the forecasts read only the long ones) and adds nothing to S2 and
    # H12 in a draw, but it is in H11's refit; one with no class choice adds nothing at all
    root = paths.RESULTS / "measure" / source
    measured = {str(d) for d in root.iterdir() if d.is_dir() and (d / "manifest.json").exists()} if root.exists() else set()
    names = sorted(measured | set(clusters))
    rng = np.random.default_rng(int(settings["seed"]))

    def readings(pick: list[str]) -> dict:
        w_draws, a_hot, a_best, gain = [], [], [], []
        for _ in range(inner):
            sub = [pick[i] for i in rng.integers(len(pick), size=len(pick))]
            w = forecast.where_draw(per, sub)
            c = forecast.crossing_draw(scores, sub)
            if w.get("forces") is not None and best_w and w.get(best_w) is not None:
                w_draws.append(w["forces"] - w[best_w])
                if w.get("uniform") is not None and w["forces"] > w["uniform"]:
                    gain.append((w["forces + metrics"] - w["forces"]) / (w["forces"] - w["uniform"]))
            if c.get("forces") is not None:
                if c.get("changes") is not None:
                    a_hot.append(c["forces"] - c["changes"])
                if best_a and c.get(best_a) is not None:
                    a_best.append(c["forces"] - c[best_a])
        lo = lambda xs: interval(xs)[0]
        hi = lambda xs: interval(xs)[1]
        s2 = all(v is not None for v in (lo(w_draws), hi(gain), lo(a_best))) and lo(w_draws) > 0 and hi(gain) < share \
            and lo(a_best) > 0
        h12 = lo(a_hot) is not None and lo(a_hot) > 0
        fo = parts.fit_forcing([clusters[n] for n in pick if n in clusters])
        h11 = fo is not None and "sinew" in fo.names and fo.coef("sinew") - fo.crit * fo.se[fo.names.index("sinew")] > 0
        return {"S2": s2, "H12": h12, "H11": h11}

    res = {}
    prog = Progress(f"power for paper B from {source}", total=len(sizes) * replications, unit="resampled samples",
                    every=20)
    for n in sizes:
        reps = []
        for _ in range(replications):
            pick = [names[i] for i in rng.integers(len(names), size=n)]
            reps.append(readings(pick))
            prog.step(note=f"{n} repositories")
        res[n] = {h: float(np.mean([r[h] for r in reps])) for h in ("S2", "H12", "H11")}
    prog.done()
    out = OUT / source
    out.mkdir(parents=True, exist_ok=True)
    (out / "power.json").write_text(json.dumps({"source": source, "repositories available": len(names), "sizes": res,
                                                "replications": replications, "inner": inner}, indent=1) + "\n")
    L = [f"# Power for paper B, from {source}", "",
         f"Resampling the {len(names)} exploratory repositories to each confirming size, {replications} times; S2 and H12 "
         f"read on the held-out scores of the histories long enough for them (PLAN.md §11 row 30) with {inner} inner "
         "resamples, H11 from a refit of the forcing logit on every history drawn. Generated by "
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
    ap.add_argument("--start", type=int, default=40, help="classes at the start")
    a = ap.parse_args()
    if a.histories:
        out = run_histories(a.source, a.sizes, a.replications)
    else:
        out = run(a.source, a.chains, a.checkpoints, a.replications, a.start)
    print((out / "POWER.md").read_text())


if __name__ == "__main__":
    main()
