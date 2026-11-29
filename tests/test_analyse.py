"""The analysis end to end on synthetic chains of two arms: every statistic, the bootstrap, the
forecasts with their intervals, the hypothesis rows and Holm."""

import numpy as np

from placement_choice.model import analyse
from placement_choice.model.data import load_cluster
from placement_choice.model.synth import Truth, dataset

SETTINGS = {"horizon_share": 0.5, "equivalence_margin": 0.5, "forecast_margin": 0.01, "simulations": 8,
            "forecast_split": 0.6}
DS = {"name": "synthetic", "kind": "chains", "role": "exploration",
      "sources": [{"arm": "spring"}, {"arm": "officefloor"}]}


def test_analysis_runs_and_reads_every_hypothesis(tmp_path):
    truths = {"spring": Truth(checkpoints=40), "officefloor": Truth(checkpoints=40, birth={"one": 0.5, "mutative": -0.5, "stage": -1.0})}
    root = dataset(tmp_path, truths, 4, seed=3)
    arms = {a: [load_cluster(p, a, split=0.6) for p in sorted(root.glob(f"{a}-chain*"))] for a in truths}
    point = analyse.stats(DS, arms, SETTINGS)
    assert point["H1 log odds ratio of birth"] < 0              # spring opens fewer classes, by construction
    draws = analyse.bootstrap(lambda x: analyse.stats(DS, x, SETTINGS), arms, 12, 1)
    fc, fpoint, fdraws = analyse.forecasts(DS, arms, SETTINGS, 2, 12)
    point.update(fpoint)
    draws.update(fdraws)
    rows = analyse.hypotheses(DS, point, draws, SETTINGS, registered=False)
    hs = {r["hypothesis"] for r in rows}
    assert {"H1", "H2", "H3", "H4", "H5", "H6", "H7", "H10", "H12", "H14", "S1", "S2"} <= hs
    assert all(r.get("holm") for r in rows if r["family"] in ("paper A", "paper B") and r["p"] is not None)
    assert fc["spring"]["where"]["forces"] is not None
    assert point["H10 fill ratio [spring]"] is None or np.isfinite(point["H10 fill ratio [spring]"])
