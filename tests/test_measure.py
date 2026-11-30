from placement_choice import chains, measure


def test_gini():
    assert measure.gini([1, 1, 1]) == 0
    assert abs(measure.gini([0, 0, 10]) - 0) < 1e-9          # one positive value: no spread among them
    assert measure.gini([1, 3]) > 0


def test_class_key_follows_package_and_name():
    assert measure.class_key("src/a/B.java", "B") == "src/a/B"
    assert measure.class_key("src/a/B.java", "B$Inner") == "src/a/B.Inner"


def test_choice_class():
    r = {"type": "A", "field_types": {"repo": "Repo"}}
    places = {"B.java": {"classes": [{"name": "B", "injected_types": ["Repo"]}]}}
    assert measure.choice_class(r, [], [], [], places) is None             # bound to nothing of its class
    assert measure.choice_class(r, ["state"], [], [], places) == 0          # its own state: forced
    assert measure.choice_class(r, [], [], ["helper"], places) == 0         # its own method: forced
    assert measure.choice_class(r, ["repo"], ["repo"], [], places) == 1     # an injected dependency B also has


def test_sinew_rows_track_changes_and_reuse():
    # x is bound by every change: re-used beyond chance once there are enough changes
    p = [{"cp": cp, "cls": "A", "placed": True, "edits": 0, "removed": 0, "members": f"x n{cp}"} for cp in range(1, 9)]
    p.append({"cp": 9, "cls": "A", "placed": False, "edits": 1, "removed": 0, "members": ""})
    rows = measure.sinew_rows(p, lambda cls, cp: 20)
    assert [r["changes"] for r in rows] == list(range(1, 10))
    assert rows[0]["sinew"] == 0 and rows[0]["kind"] == "early"     # a change of one is not change
    assert rows[7]["kind"] == "single" and rows[7]["sinew"] == 8 and rows[7]["core"] == "x"
    assert rows[8]["placed_changes"] == 8 and rows[8]["sinew"] == 8   # an edit changes it, binding nothing
    assert sum(r["gained"] for r in rows) == rows[-1]["sinew"]


def test_stack_roots():
    doc = {"layers": {"backend": {"root": "backend/src/main/java", "config_globs": ["backend/src/main/resources/officefloor/**"]}}}
    r = chains.roots_from_stack(doc)
    assert r == {"java_src": "backend/src/main/java/", "wiring_root": "backend/src/main/resources/officefloor/"}


def test_metric_units_include_split_and_end():
    units = [measure.Unit(n, "c", "p") for n in range(1, 61)]
    at = measure.metric_units(units, 0.6, every=5)
    assert {1, 6, 37, 60} <= at


def test_forced_ignores_injection_and_says_what_held_the_code():
    """PLAN.md §11 row 11: a field is a field, so code bound only to an injected field is forced; what
    held it, and whether another class could have, are written beside."""
    base = {"kind": "host", "unit": "cp3", "path": "A.java", "type": "A", "signature": "m()", "before_path": "A.java",
            "before_type": "A", "host_new": False, "class_new": False, "injected": False, "pre_positions": 9,
            "added": 4, "moved_rm": 0, "moved_text": 0, "removed": 0, "field_types": {"repo": "Repo"}}
    run = lambda **k: {"replaces": 0, "binding_field": [], "binding_field_injected": [], "binding_class_method": [],
                       "binding_method": [], "binding_method_all": [], **k}
    places = {"cp3": {"B.java": {"classes": [{"name": "B", "injected_types": ["Repo"]}]}}}
    rows = measure.placement_rows(
        [{**base, "runs": [run(binding_field=["repo"], binding_field_injected=["repo"])]},
         {**base, "signature": "n()", "runs": [run(binding_field=["count"])]},
         {**base, "signature": "o()", "runs": [run(binding_method_all=["service"])]}], places, {})
    by_injected, by_own, free = rows
    assert by_injected["forced"] and by_injected["held_by"] == "injected" and not by_injected["forced_necessity"]
    assert by_own["forced"] and by_own["held_by"] == "own" and by_own["forced_necessity"]
    assert not free["forced"] and free["held_by"] == "" and free["params_injected"] == 1


def test_breakups_and_fix_commits():
    """The outside measures of a black hole (PLAN.md §11 row 12)."""
    loc = lambda p: {"filePath": p}
    found = [{"unit": "cp7", "refactorings": [
        {"type": "Extract Class", "leftSideLocations": [loc("src/a/Big.java")], "rightSideLocations": [loc("src/a/Part.java")]},
        {"type": "Rename Method", "leftSideLocations": [loc("src/a/Big.java")], "rightSideLocations": [loc("src/a/Big.java")]},
        {"type": "Move Method", "leftSideLocations": [loc("src/test/java/T.java")], "rightSideLocations": []}]}]
    assert measure.breakup_rows(found) == [{"cp": 7, "cls": "src/a/Big", "kind": "Extract Class"}]
    assert measure.FIX.search("Fixes NPE in parser") and measure.FIX.search("closes #12")
    assert not measure.FIX.search("Add prefix option") and not measure.FIX.search("Debug logging")
