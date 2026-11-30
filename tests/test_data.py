"""The measured tables to the model's data, on a synthetic chain whose truth is known."""

import numpy as np

from placement_choice.model.data import choice_matrix, load_cluster
from placement_choice.model.synth import Truth, chain


def test_synthetic_chain_reads_back(tmp_path):
    chain(Truth(checkpoints=30), np.random.default_rng(5), tmp_path / "a-chain0")
    c = load_cluster(tmp_path / "a-chain0", "a")
    assert c.choices
    seen = set()
    for ch in c.choices:
        assert ch.born == (ch.cls not in ch.cand)
        if not ch.born:
            i = ch.chosen_index
            # mass is the earlier class choices into the class
            earlier = sum(1 for x in c.choices if x.cls == ch.cls and x.cp < ch.cp)
            assert ch.feats["mass"][i] == earlier
        seen.add(ch.cls)
    X, g, y, cl = choice_matrix([c], ["mass", "size"])
    starts = np.r_[0, np.flatnonzero(np.diff(g)) + 1]
    assert np.all(np.add.reduceat(y.astype(int), starts) >= 1)


def test_edits_are_not_new_lines(tmp_path):
    chain(Truth(checkpoints=20), np.random.default_rng(6), tmp_path / "a-chain0")
    c = load_cluster(tmp_path / "a-chain0", "a")
    import csv
    rows = list(csv.DictReader((tmp_path / "a-chain0" / "placements.csv").open()))
    new = sum(r["new_lines"] == "True" for r in rows)
    per_cp = {}
    for r in rows:
        if r["new_lines"] == "True":
            per_cp.setdefault(r["cp"], set()).add(r["cls"])
    assert len(c.choices) == sum(len(v) for v in per_cp.values()) <= new


def test_home_and_mutative_by_line(tmp_path):
    chain(Truth(checkpoints=30), np.random.default_rng(7), tmp_path / "a-chain0")
    c = load_cluster(tmp_path / "a-chain0", "a")
    for ch in c.choices:
        edited = c.edits_at.get(ch.cp, {})
        assert ch.mutative == bool(edited)
        if not ch.born:
            assert ch.feats["home"][ch.chosen_index] == edited.get(ch.cls, 0)
    assert any(ch.labelled for ch in c.choices) and any(ch.mutative and not ch.labelled for ch in c.choices)
