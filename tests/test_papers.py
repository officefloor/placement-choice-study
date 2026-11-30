"""The paper scripts end to end on synthetic results: every table and figure is gathered from the
analysis outputs, and nothing is computed anew."""

from placement_choice import paper, paths
from placement_choice.model import analyse
from placement_choice.model.data import load_cluster
from placement_choice.model.synth import Truth, dataset

SETTINGS = {"horizon_share": 0.5, "equivalence_band": [0.8, 1.25], "adds_little_share": 0.1, "simulations": 4,
            "forecast_split": 0.6}
NAME = "petclinic-just-solve-202608100006"          # an exploration data set with arms spring, officefloor


def test_paper_drafts(tmp_path, monkeypatch):
    truths = {"spring": Truth(checkpoints=30), "officefloor": Truth(checkpoints=30, birth={"one": 0.5, "mutative": -0.5, "stage": -1.0})}
    root = dataset(tmp_path / "data", truths, 3, seed=9)
    arms = {a: [load_cluster(p, a, split=0.6) for p in sorted(root.glob(f"{a}-chain*"))] for a in truths}
    model = tmp_path / "results" / "model"
    ds = {"name": NAME, "kind": "chains", "role": "exploration", "sources": [{"arm": "spring"}, {"arm": "officefloor"}]}
    analyse.write(ds, arms, SETTINGS, model / NAME, B=10, seed=1, registered=False)
    monkeypatch.setattr(paths, "RESULTS", tmp_path / "results")
    monkeypatch.setattr(paper, "MODEL", model)
    from paperA import tables as a_tables
    from paperB import tables as b_tables
    for mod, key in ((a_tables, "A"), (b_tables, "B")):
        p = paper.Paper(key, [NAME])
        mod.build(p)
        __import__(f"paper{key}.figures", fromlist=["build"]).build(p)
        p.finish("test")
        out = tmp_path / "results" / f"paper{key}-draft"
        assert (out / "INDEX.md").exists() and (out / "table2_tests.md").exists()
        assert "Draft from exploration data" in (out / "table2_tests.md").read_text()
        assert list((out / "figures").glob("*.png"))
        assert not p.missing, p.missing
    t2 = (tmp_path / "results" / "paperA-draft" / "table2_tests.md").read_text()
    assert "H1" in t2 and "H3" in t2 and "H4" in t2
