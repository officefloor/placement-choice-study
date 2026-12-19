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


HIST = {"name": "synthetic-history", "kind": "history", "role": "exploration"}


def _histories(tmp_path):
    """Three long histories (40 units) and three short ones (10), read as one data set of histories."""
    truths = {"long": Truth(checkpoints=40), "short": Truth(checkpoints=10)}
    root = dataset(tmp_path, truths, 3, seed=11)
    every = [load_cluster(p, "history", split=0.6) for p in sorted(root.glob("*-chain*"))]
    return every, [c for c in every if "long-" in c.name]


def test_short_histories_are_left_out_of_the_readings_made_per_history(tmp_path):
    """PLAN.md §11 row 30: the pooled fits use every history; concentration, the black holes and the
    forecasts only those with at least 20 units. Chains are never cut."""
    every, long = _histories(tmp_path)
    assert {len(c.units) for c in every} == {40, 10}
    settings = {**SETTINGS, "history_min_units": 20}
    assert analyse.long_enough(HIST, every, settings) == long
    assert analyse.long_enough(DS, every, settings) == every
    assert analyse.min_units(SETTINGS) == analyse.MIN_UNITS == 20
    both = analyse.stats(HIST, {"history": every}, settings)
    only = analyse.stats(HIST, {"history": long}, settings)
    for k in ("top-3 share [history]", "effective classes [history]", "method-level top-3 share [history]",
              "evolving classes early [history]", "evolving classes too early to tell [history]"):
        assert both[k] == only[k], k
    from placement_choice.model import parts
    assert both["birth rate [history]"] == parts.birth_rate(every)["all"] != only["birth rate [history]"]
    _, fa, _ = analyse.forecasts(HIST, {"history": every}, settings, 2, 4)
    _, fl, _ = analyse.forecasts(HIST, {"history": long}, settings, 2, 4)
    assert fa == fl


def test_short_histories_counted_by_tier(tmp_path, monkeypatch):
    """Every measured repository is counted, those with no units among them (the model never loads them)."""
    from placement_choice import histories
    root = tmp_path / "measure"
    for name, n in (("a__long", 25), ("b__short", 5), ("c__none", None), ("d__long", 30)):
        d = root / name
        d.mkdir(parents=True)
        (d / "manifest.json").write_text("{}")
        if n is not None:
            (d / "units.csv").write_text("cp,commit\n" + "".join(f"{i},x\n" for i in range(n)))
    (root / "e__unfinished").mkdir()                                  # no manifest: not measured yet
    sample = tmp_path / "sample.csv"
    sample.write_text("full_name,tier\na/long,high\nb/short,low\nc/none,low\nd/long,low\n")
    monkeypatch.setattr(histories, "sample_csv", lambda name: sample)
    got = analyse.short_histories(HIST, SETTINGS, root)
    assert got["min_units"] == 20
    assert got["by tier"] == {"high": {"measured": 1, "below the minimum": 0, "no units": 0},
                              "low": {"measured": 3, "below the minimum": 2, "no units": 1}}
    assert got["all"] == {"measured": 4, "below the minimum": 2, "no units": 1}
    assert analyse.short_histories(DS, SETTINGS, root) is None
