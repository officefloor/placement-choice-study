import json

import pytest

from placement_choice import measure, tools


def _write(path, records):
    path.write_text("".join(json.dumps(r) + "\n" for r in records))


def test_grouped_jsonl_groups_one_unit_at_a_time(tmp_path):
    p = tmp_path / "a.jsonl"
    _write(p, [{"unit": "cp1", "n": 1}, {"unit": "cp1", "n": 2}, {"unit": "cp3", "n": 3}])
    assert [(u, [r["n"] for r in rs]) for u, rs in tools.grouped_jsonl(p)] == \
        [("cp1", [1, 2]), ("cp3", [3])]


def test_grouped_jsonl_refuses_a_unit_that_comes_back(tmp_path):
    p = tmp_path / "a.jsonl"
    _write(p, [{"unit": "cp1"}, {"unit": "cp2"}, {"unit": "cp1"}])
    with pytest.raises(ValueError):
        list(tools.grouped_jsonl(p))


def test_groups_skip_a_unit_with_no_records(tmp_path):
    p = tmp_path / "a.jsonl"
    _write(p, [{"unit": "cp1", "n": 1}, {"unit": "cp3", "n": 3}])
    g = measure._Groups(p)
    assert [r["n"] for r in g.take("cp1")] == [1]
    assert g.take("cp2") == []
    assert [r["n"] for r in g.take("cp3")] == [3]
    g.done()


def test_groups_done_refuses_unread_records(tmp_path):
    p = tmp_path / "a.jsonl"
    _write(p, [{"unit": "cp2"}])
    g = measure._Groups(p)
    assert g.take("cp1") == []
    with pytest.raises(ValueError):
        g.done()


def _trees(tmp_path, full):
    t = measure.Trees.__new__(measure.Trees)
    t.full = full
    t.units = [measure.Unit(1, "c1", "p1"), measure.Unit(2, "c2", "p2")]
    t.removed = {"cp1": [], "cp2": [] if full else ["A.java"]}
    t.places_path = tmp_path / "places.jsonl"
    t.shape_path = tmp_path / "shape.jsonl"
    _write(t.places_path, [{"unit": "cp1", "path": "A.java", "classes": []},
                           {"unit": "cp2", "path": "B.java", "classes": []}])
    _write(t.shape_path, [{"kind": "shape", "unit": "cp1", "path": "A.java"},
                          {"kind": "shape", "unit": "cp2", "path": "B.java"}])
    return t


def test_walk_histories_remove_the_units_files_and_keep_one_running_tree(tmp_path):
    seen = [(u.tag, set(p), set(s)) for u, p, s in _trees(tmp_path, full=False).walk()]
    assert seen == [("cp1", {"A.java"}, {"A.java"}), ("cp2", {"B.java"}, {"B.java"})]


def test_walk_chains_yield_each_units_whole_tree(tmp_path):
    seen = [(u.tag, set(p), set(s)) for u, p, s in _trees(tmp_path, full=True).walk()]
    assert seen == [("cp1", {"A.java"}, {"A.java"}), ("cp2", {"B.java"}, {"B.java"})]
