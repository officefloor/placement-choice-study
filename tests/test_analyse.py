"""The analysis end to end on synthetic chains of two arms: every statistic, the bootstrap, the
forecasts with their intervals, the hypothesis rows and Holm."""

import numpy as np

from placement_choice.model import analyse
from placement_choice.model.data import load_cluster
from placement_choice.model.synth import Truth, dataset

SETTINGS = {"horizon_share": 0.5, "equivalence_band": [0.8, 1.25], "adds_little_share": 0.1, "simulations": 8,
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
    assert {"H1", "H2", "H3", "H4", "H5", "H7", "H9", "H10", "H12", "S1", "S2", "S3", "D4", "births", "sinew"} <= hs
    assert not {"H6", "H14"} & hs                               # handlers are not read
    assert {r["hypothesis"] for r in rows if r["family"] == "paper A"} == {"H1", "H3", "H4"}
    assert {r["hypothesis"] for r in rows if r["family"] == "paper B"} == {"S2", "H12"}
    assert all(r.get("holm") for r in rows if r["family"] in ("paper A", "paper B") and r["p"] is not None)
    sim = analyse.simulation(DS, arms, SETTINGS, 4)
    analyse.h8_rows(rows, sim)
    assert any(r["statistic"].startswith("H8 gap closed") for r in rows)
    assert fc["spring"]["where"]["forces"] is not None
    assert point["H10 fill ratio [spring]"] is None or np.isfinite(point["H10 fill ratio [spring]"])


def test_extra_form_rows(tmp_path):
    truths = {"noencapsulation": Truth(checkpoints=30, birth={"one": 0.8, "mutative": -0.5, "stage": -1.0}),
              "spring": Truth(checkpoints=30), "officefloor": Truth(checkpoints=30)}
    root = dataset(tmp_path, truths, 3, seed=5)
    arms = {a: [load_cluster(p, a, split=0.6) for p in sorted(root.glob(f"{a}-chain*"))] for a in truths}
    ds = {**DS, "extra_form": "D", "sources": [{"arm": a} for a in truths]}
    point = analyse.stats(ds, arms, SETTINGS)
    draws = analyse.bootstrap(lambda x: analyse.stats(ds, x, SETTINGS), arms, 12, 1)
    rows = analyse.hypotheses(ds, point, draws, SETTINGS, registered=False)
    d1 = [r for r in rows if r["hypothesis"] == "D1"]
    assert len(d1) == 2 and all(r["family"] == "extra forms" for r in d1)
    assert point["log odds ratio of birth, noencapsulation against spring"] > 0


def test_front_ends_are_strata_and_read_apart(tmp_path):
    """PLAN.md §11 row 18: chains are resampled within their stack, and each front-end pair is read."""
    truths = {"spring": Truth(checkpoints=30), "officefloor": Truth(checkpoints=30, birth={"one": 0.5, "mutative": -0.5, "stage": -1.0})}
    root = dataset(tmp_path, truths, 4, seed=9)
    arms = {a: [load_cluster(p, a, split=0.6) for p in sorted(root.glob(f"{a}-chain*"))] for a in truths}
    for cl in arms.values():
        for i, c in enumerate(cl):
            c.stratum = "angular" if i < 2 else "tanstack"
    assert analyse.front_ends(arms) == ["angular", "tanstack"]
    draw = analyse.resample(arms, np.random.default_rng(1))
    for cl in draw.values():
        assert sorted(c.stratum for c in cl) == ["angular", "angular", "tanstack", "tanstack"]
    point = analyse.stats(DS, arms, SETTINGS)
    assert point["H1 log odds ratio of birth (angular)"] < 0 and "sinew slope [spring] (tanstack)" in point
    rows = analyse.hypotheses(DS, point, {}, SETTINGS, registered=False, front=analyse.front_ends(arms))
    assert any(r["what"].endswith("tanstack only") and r["family"] == "reading" for r in rows)
