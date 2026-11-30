"""The R cross-check of the conditional logit (PLAN.md §8.2; phase 0 and again before the tag).

A synthetic data set is fitted here and by R's survival::clogit and mclogit (R/crosscheck.R). Units
that chose more than one existing class are left out, so all three fit the same single-choice model.
The estimates must agree to 1e-4 and the model-based standard errors to 1e-3.

    python -m placement_choice.model.crosscheck
"""

from __future__ import annotations

import csv
import json
import subprocess
import tempfile
from pathlib import Path

import numpy as np

from .. import manifest, paths
from ..progress import phase
from . import fitting
from .data import choice_matrix, load_cluster
from .synth import Truth, dataset

OUT = paths.RESULTS / "selftest" / "crosscheck"
FEATURES = ["mass", "size", "home", "sinew"]
TOL_BETA, TOL_SE = 1e-4, 1e-3


def run(seed: int = 7) -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="crosscheck_") as d:
        root = dataset(Path(d), {"a": Truth()}, 10, seed)
        clusters = [load_cluster(p, "a") for p in sorted(root.iterdir())]
    X, g, y, cl = choice_matrix(clusters, FEATURES)
    starts = np.r_[0, np.flatnonzero(np.diff(g)) + 1]
    sizes = np.diff(np.r_[starts, len(g)])
    single = np.repeat(np.add.reduceat(y.astype(int), starts) == 1, sizes)
    X, g, y, cl = X[single], g[single], y[single], cl[single]
    fit = fitting.clogit(X, g, y, cl, FEATURES)
    data = OUT / "data.csv"
    with data.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["unit", "cluster", "chosen"] + FEATURES)
        names = {c: i for i, c in enumerate(sorted(set(cl)))}
        for i in range(len(g)):
            w.writerow([int(g[i]), names[cl[i]], int(y[i])] + [f"{v:.12g}" for v in X[i]])
    with phase("R cross-check", "survival::clogit and mclogit in R", kind="R cross-check"):
        subprocess.run(["Rscript", str(paths.ROOT / "R" / "crosscheck.R"), str(data), str(OUT / "r.json")],
                       check=True, cwd=paths.ROOT)
    r = json.loads((OUT / "r.json").read_text())
    se_model = np.sqrt(np.diag(fit.cov_model))
    res = {"features": FEATURES, "units": int(len(starts)), "python": {"beta": fit.beta.tolist(), "se": se_model.tolist(),
                                                                      "se_cluster": fit.se.tolist(), "loglik": fit.loglik},
           "R": r}
    d_surv = float(np.max(np.abs(fit.beta - np.array(r["survival"]["beta"]))))
    d_mc = float(np.max(np.abs(fit.beta - np.array(r["mclogit"]["beta"]))))
    d_se = float(np.max(np.abs(se_model - np.array(r["survival"]["se"]))))
    res.update({"max_beta_diff_survival": d_surv, "max_beta_diff_mclogit": d_mc, "max_se_diff_survival": d_se,
                "pass": d_surv < TOL_BETA and d_mc < TOL_BETA and d_se < TOL_SE})
    (OUT / "crosscheck.json").write_text(json.dumps(res, indent=1) + "\n")
    L = ["# R cross-check of the conditional logit", "", "| Feature | Python | survival::clogit | mclogit | SE Python | SE survival |",
         "|---|---|---|---|---|---|"]
    for i, f in enumerate(FEATURES):
        L.append(f"| {f} | {fit.beta[i]:.6f} | {r['survival']['beta'][i]:.6f} | {r['mclogit']['beta'][i]:.6f} | "
                 f"{se_model[i]:.6f} | {r['survival']['se'][i]:.6f} |")
    L += ["", f"Largest difference: estimates {max(d_surv, d_mc):.2e} (tolerance {TOL_BETA}), errors {d_se:.2e} "
          f"(tolerance {TOL_SE}). Pass: **{'yes' if res['pass'] else 'NO'}**."]
    (OUT / "CROSSCHECK.md").write_text("\n".join(L) + "\n")
    manifest.write(OUT, "R cross-check", seeds={"synthetic": seed}, extra={"R": r.get("versions")})
    return res


def main() -> None:
    res = run()
    print((OUT / "CROSSCHECK.md").read_text())
    if not res["pass"]:
        raise SystemExit("R cross-check FAILED")


if __name__ == "__main__":
    main()
