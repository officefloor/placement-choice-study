"""Parameter recovery (PLAN.md §8.1, phase 0): the main proof the model code is right.

Data are simulated from known forces (``synth``), written as measured tables, read back through the
same code the real data go through, and fitted. Over many replications, each true value should lie
inside its fitted 95% interval about 95% of the time (coverage), and the estimates should centre on
it (bias). Sinew is read from the members bound by the measurement's own code (cores.py), so the
sinew a placement gains is not a parameter: the loop is checked by its direction (a forced placement
gains more sinew than a chosen one, PLAN.md H7) over the replications.

Row 31's refit (convention or mass) is recovered on data of its own (``CONVENTION``): classes with
roles and methods of kinds, files the agent read, choices drawn with the roles' constants, kin and
the read term beside the core forces; the refit's mass, kin, read and role constants (against role
none), and the chance of a read on mass (salience), checked the same way.

    python -m placement_choice.model.recovery [--replications R] [--chains C]
"""

from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path

import numpy as np

from .. import manifest, paths
from ..progress import Progress
from . import convention, parts
from .data import CORE, Convention, load_cluster, role_of
from .synth import Truth, dataset

OUT = paths.RESULTS / "selftest" / "recovery"
FEATURES = ["mass", "size", "home", "sinew"]
#: The coverage below which a parameter fails recovery (95% intervals; Monte Carlo error at R = 100 is
#: about 2 points, and cluster-robust errors with few chains run a little narrow).
MIN_COVERAGE = 0.85
#: Row 31's synthetic roles (an annotation, "" for none), their constants against none, and kin. Role
#: none is the commonest, so it is the reference the refit sets at 0.
CONVENTION = {"roles": {"": 0.0, "Service": 1.0, "RestController": -0.7, "Repository": 0.5},
              "role_p": [0.4, 0.2, 0.2, 0.2], "kin": 0.8, "kinds": ["", "GetMapping", "Transactional"],
              # reading c: the agent reads a class's file with chance logistic(-1 + 0.6 log(1 + mass)); a read
              # class takes the choice's weight 0.9 more
              "read": {"weight": 0.9, "logit": [-1.0, 0.6]}}


def replicate(t: Truth, chains: int, seed: int) -> dict:
    with tempfile.TemporaryDirectory(prefix="recovery_") as d:
        root = dataset(Path(d), {"a": t}, chains, seed)
        clusters = [load_cluster(p, "a") for p in sorted(root.iterdir())]
        clusters = [c for c in clusters if c is not None]
        birth = parts.fit_birth(clusters)
        choice = parts.fit_choice(clusters, FEATURES)
        forcing = parts.fit_forcing(clusters)
        lp = parts.loop(clusters)
    out = {}
    for part, fit, truth in (("birth", birth, t.birth), ("choice", choice, t.choice), ("forcing", forcing, t.forcing)):
        if fit is None:
            continue
        for name, true in truth.items():
            if name in fit.names:
                i = fit.names.index(name)
                b, s = float(fit.beta[i]), float(fit.se[i])
                out[f"{part}.{name}"] = {"true": true, "est": b, "se": s, "covered": abs(b - true) <= fit.crit * s}
    if lp["gain_forced"] is not None and lp["gain_chosen"] is not None:
        out["loop.forced_minus_chosen"] = {"true": "above 0", "est": lp["gain_forced"] - lp["gain_chosen"]}
    return out


def replicate_convention(chains: int, seed: int) -> dict:
    """Row 31's refit on data drawn with role constants and kin beside the core forces."""
    t = Truth(convention=CONVENTION)
    conv = Convention(min_role_classes=1)
    with tempfile.TemporaryDirectory(prefix="recovery_convention_") as d:
        root = dataset(Path(d), {"a": t}, chains, seed)
        clusters = [c for c in (load_cluster(p, "a", convention=conv) for p in sorted(root.iterdir())) if c is not None]
        ref = convention.reference_role(clusters)
        fit, _ = convention.fit_role(clusters, ref=ref, read=True)
        lg = convention.read_on_mass(clusters)
    out = {}
    if fit is None or ref != "none":
        return out
    truth = {**{f: t.choice[f] for f in CORE}, "kin": CONVENTION["kin"], "read": CONVENTION["read"]["weight"],
             **{f"role:{role_of('class', r, '', conv)}": v for r, v in CONVENTION["roles"].items() if r}}
    for part, f, tr in (("convention", fit, truth),
                        ("salience", lg, dict(zip(["one", "mass"], CONVENTION["read"]["logit"])))):
        for name, true in tr.items():
            if f is not None and name in f.names:
                i = f.names.index(name)
                b, s = float(f.beta[i]), float(f.se[i])
                out[f"{part}.{name}"] = {"true": true, "est": b, "se": s, "covered": abs(b - true) <= f.crit * s}
    return out


def run(replications: int, chains: int, seed: int) -> dict:
    t = Truth()
    prog = Progress("parameter recovery", total=replications, unit="synthetic data sets", every=20)
    reps = []
    for r in range(replications):
        reps.append({**replicate(t, chains, seed + r), **replicate_convention(chains, seed + 10_000 + r)})
        prog.step()
    prog.done()
    summary = {}
    for k in reps[0]:
        xs = [r[k] for r in reps if k in r and r[k]["est"] is not None]
        est = np.array([x["est"] for x in xs])
        true = xs[0]["true"]
        row = {"true": true, "mean": float(est.mean()),
               "bias": float(est.mean() - true) if isinstance(true, (int, float)) else None,
               "sd": float(est.std(ddof=1)) if len(est) > 1 else None, "replications": len(xs)}
        if "covered" in xs[0]:
            row["coverage"] = float(np.mean([x["covered"] for x in xs]))
            row["mean_se"] = float(np.mean([x["se"] for x in xs]))
            row["pass"] = row["coverage"] >= MIN_COVERAGE
        else:
            row["positive"] = float(np.mean(est > 0))
            row["pass"] = row["mean"] > 0 and row["positive"] >= 0.8
        summary[k] = row
    return {"truth": t.__dict__, "chains": chains, "replications": replications, "seed": seed,
            "parameters": summary, "all_pass": all(v["pass"] for v in summary.values())}


def write(res: dict) -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "recovery.json").write_text(json.dumps(res, indent=1) + "\n")
    L = ["# Parameter recovery", "",
         f"{res['replications']} synthetic data sets of {res['chains']} chains, each read back through the measured-table "
         "code and fitted. Coverage: how often the 95% interval (cluster-robust, t on chains − 1) holds the true value (should be near 0.95; fails below "
         f"{MIN_COVERAGE}). Generated by `python -m placement_choice.model.recovery`.", "",
         "| Parameter | True | Mean estimate | Bias | SD of estimates | Mean SE | Coverage | Pass |",
         "|---|---|---|---|---|---|---|---|"]
    f = lambda v: "–" if v is None else f"{v:.3f}"
    for k, v in res["parameters"].items():
        L.append(f"| {k} | {v['true']} | {f(v['mean'])} | {f(v['bias'])} | {f(v['sd'])} | {f(v.get('mean_se'))} | "
                 f"{f(v.get('coverage'))} | {'yes' if v['pass'] else 'NO'} |")
    L += ["", "The loop has no true value (sinew is read by the measurement from the members bound): it passes when "
          "the mean is above 0 and at least 80% of replications are.", "",
          f"All pass: **{'yes' if res['all_pass'] else 'NO'}**."]
    (OUT / "RECOVERY.md").write_text("\n".join(L) + "\n")
    manifest.write(OUT, "parameter recovery", seeds={"recovery": res["seed"]},
                   settings={"replications": res["replications"], "chains": res["chains"], "min_coverage": MIN_COVERAGE})
    return OUT


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--replications", type=int, default=100)
    ap.add_argument("--chains", type=int, default=10)
    ap.add_argument("--seed", type=int, default=20261129)
    a = ap.parse_args()
    res = run(a.replications, a.chains, a.seed)
    print((write(res) / "RECOVERY.md").read_text())
    if not res["all_pass"]:
        raise SystemExit("parameter recovery FAILED: see results/selftest/recovery/RECOVERY.md")


if __name__ == "__main__":
    main()
