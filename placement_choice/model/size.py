"""The tests themselves, tried where the answer is known (PLAN.md §8.1, phase 0; §11 row 10).

Parameter recovery shows the fits return the forces put in. This shows the *tests* paper A will run
(the cluster bootstrap over ten chains an arm, the readings of ``analyse.hypotheses``) do not pass
when there is nothing to find. Two synthetic worlds, both arms drawn from the same forces:

- **no force:** sinew does not raise forcing at all, but each class has a lasting leaning of its own
  to be forced (``synth.Truth.trait_sd``). Sinew and forcing still rise together across classes, as
  both are read from the class's bindings. H1 (the arms' births are the same), H3's slope (no force)
  and H4 (the arms are the same) should each pass in about 2.5% of data sets (a whole 95% interval on
  one side). The slope with the classes pooled is shown beside H3's: it is what the within-class
  slope replaced.
- **the band's edge:** sinew forces in both arms, the first arm's slope at the floor of the band
  times the second's. H3's "one law" should pass in about 5% of data sets (two one-sided tests at 5%).

A test fails the check when it passes in more than ``MAX_FALSE_PASS`` of the data sets.

    python -m placement_choice.model.size [--replications R] [--bootstrap B] [--chains C]
"""

from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path

import numpy as np

from .. import manifest, paths, registry
from ..progress import Progress
from . import analyse, parts
from .data import load_cluster
from .synth import Truth, dataset

OUT = paths.RESULTS / "selftest" / "size"
#: Monte Carlo error at R = 100 is about 2 points on 2.5% and 5%; above this a test passes too easily.
MAX_FALSE_PASS = 0.10
TRAIT_SD = 1.5
SLOPE = 0.75


def worlds(band: tuple[float, float]) -> dict[str, dict[str, Truth]]:
    def truth(sinew: float, trait: float) -> Truth:
        t = Truth(trait_sd=trait)
        t.forcing = {**t.forcing, "sinew": sinew}
        return t
    return {"no force": {"A": truth(0.0, TRAIT_SD), "B": truth(0.0, TRAIT_SD)},
            "the band's edge": {"A": truth(band[0] * SLOPE, 0.0), "B": truth(SLOPE, 0.0)}}


def lo(xs: list[float], level: float) -> float | None:
    return analyse.interval(xs, level)[0]


def passes(draws: dict[str, list[float]]) -> dict[str, bool]:
    """Each test as ``analyse.hypotheses`` reads it: the whole interval on the hypothesis's side."""
    above = lambda key, level=0.95: (lo(draws.get(key, []), level) or 0.0) > 0
    hi1 = analyse.interval(draws.get("H1 log odds ratio of birth", []))[1]
    law = above("H3 slope above the band's floor", 0.90) and above("H3 slope below the band's ceiling", 0.90)
    return {"H1": hi1 is not None and hi1 < 0, "H3 slope, first arm": above("sinew slope [A]"),
            "H3 slope, both arms": above("sinew slope [A]") and above("sinew slope [B]"), "H3 one law": law,
            "H4": above("H4 black-hole volume difference")}


def replicate(truths: dict[str, Truth], chains: int, B: int, seed: int, settings: dict) -> dict[str, bool]:
    with tempfile.TemporaryDirectory(prefix="size_") as d:
        root = dataset(Path(d), truths, chains, seed)
        arms = {a: [load_cluster(p, a) for p in sorted(root.glob(f"{a}-chain*"))] for a in truths}
    draws = analyse.bootstrap(lambda x: analyse.confirm_stats(x["A"], x["B"], settings), arms, B, seed)
    out = passes(draws)
    fo = parts.fit_forcing(arms["A"])                 # the slope with the classes pooled, by its own interval
    if fo is not None and "sinew" in fo.names:
        i = fo.names.index("sinew")
        out["slope with the classes pooled, first arm"] = bool(fo.beta[i] - fo.crit * fo.se[i] > 0)
    return out


#: Per world: the tests whose pass there is a false one, and the share they should pass in.
JUDGED = {"no force": {"H1": 0.025, "H3 slope, first arm": 0.025, "H3 slope, both arms": 0.025, "H4": 0.025},
          "the band's edge": {"H3 one law": 0.05}}


def run(replications: int, B: int, chains: int, seed: int) -> dict:
    settings = registry.model(registry.load())
    band = tuple(float(x) for x in settings["equivalence_band"])
    res = {}
    prog = Progress("the tests on worlds with nothing to find", total=2 * replications, unit="synthetic data sets", every=10)
    for w, truths in worlds(band).items():
        reps = []
        for r in range(replications):
            reps.append(replicate(truths, chains, B, seed + r, settings))
            prog.step(note=w)
        res[w] = {k: float(np.mean([x[k] for x in reps if k in x])) for k in reps[0]}
    prog.done()
    ok = all(res[w][k] <= MAX_FALSE_PASS for w, ks in JUDGED.items() for k in ks)
    return {"worlds": res, "replications": replications, "bootstrap": B, "chains": chains, "seed": seed,
            "band": list(band), "trait_sd": TRAIT_SD, "all_pass": ok}


def write(res: dict) -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "size.json").write_text(json.dumps(res, indent=1) + "\n")
    L = ["# The tests, where there is nothing to find", "",
         f"{res['replications']} synthetic data sets a world, {res['chains']} chains an arm, both arms from the same "
         f"forces; each test read from {res['bootstrap']} bootstrap draws, as paper A reads it. A test fails the check "
         f"when it passes in more than {MAX_FALSE_PASS:.0%} of the data sets. Generated by "
         "`python -m placement_choice.model.size`.", "",
         "| World | Test | Should pass in about | Passed in | Check |", "|---|---|---|---|---|"]
    for w, ks in res["worlds"].items():
        for k, v in ks.items():
            want = JUDGED[w].get(k)
            L.append(f"| {w} | {k} | {'–' if want is None else f'{want:.1%}'} | {v:.1%} | "
                     f"{'shown beside' if want is None else 'ok' if v <= MAX_FALSE_PASS else 'PASSES TOO EASILY'} |")
    L += ["", f"No force: sinew does not raise forcing, and each class has a lasting leaning of its own to be forced "
          f"(SD {res['trait_sd']} on the logit). The band's edge: the first arm's slope at {res['band'][0]} of the "
          "second's. Rows marked \"shown beside\" are not judged: the pooled slope is the test H3 no longer uses, "
          "and a test in a world where its hypothesis is true is not a false pass.", "",
          f"All ok: **{'yes' if res['all_pass'] else 'NO'}**."]
    (OUT / "SIZE.md").write_text("\n".join(L) + "\n")
    manifest.write(OUT, "the tests where there is nothing to find", seeds={"size": res["seed"]},
                   settings={k: res[k] for k in ("replications", "bootstrap", "chains", "band", "trait_sd")})
    return OUT


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--replications", type=int, default=100)
    ap.add_argument("--bootstrap", type=int, default=200)
    ap.add_argument("--chains", type=int, default=10)
    ap.add_argument("--seed", type=int, default=20261130)
    a = ap.parse_args()
    res = run(a.replications, a.bootstrap, a.chains, a.seed)
    print((write(res) / "SIZE.md").read_text())
    if not res["all_pass"]:
        raise SystemExit("a test passes where there is nothing to find: see results/selftest/size/SIZE.md")


if __name__ == "__main__":
    main()
