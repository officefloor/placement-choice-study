import subprocess
from collections import Counter

import numpy as np

from placement_choice import freedom

JAVA, WIRING = "src/main/java/", "src/main/resources/officefloor/"


def _git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True, text=True).stdout.strip()


def _write(root, path, lines):
    f = root / path
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("".join(f"{x}\n" for x in lines))


def test_unit_lines_reads_new_existing_renamed_and_leaves_tests_out(tmp_path):
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "config", "user.email", "test@example.com")
    _git(tmp_path, "config", "user.name", "Test")
    body = [f"line {i}" for i in range(20)]
    _write(tmp_path, JAVA + "a/Old.java", body)
    _write(tmp_path, JAVA + "a/Moved.java", [f"moved {i}" for i in range(20)])
    _write(tmp_path, WIRING + "owners.POST.yml", ["step: one"])
    _write(tmp_path, "src/main/resources/openapi.yml", ["x: 1"])
    _write(tmp_path, JAVA + "a/Gone.java", ["class Gone {", "}", ""])
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-qm", "base")
    parent = _git(tmp_path, "rev-parse", "HEAD")

    _write(tmp_path, JAVA + "a/Old.java", body[:5] + ["rewritten"] + body[6:] + ["one more"])   # 1 rewritten, 1 added
    _write(tmp_path, JAVA + "a/New.java", ["class New {", "}"])
    (tmp_path / JAVA / "b").mkdir()
    _git(tmp_path, "mv", JAVA + "a/Moved.java", JAVA + "b/Moved.java")
    _write(tmp_path, WIRING + "owners.POST.yml", ["step: one", "step: two"])
    _write(tmp_path, "src/main/resources/openapi.yml", ["x: 1", "y: 2"])
    _write(tmp_path, "src/test/java/a/OldTest.java", ["class OldTest {}"])
    _write(tmp_path, "README.md", ["notes"])
    (tmp_path / JAVA / "a/Gone.java").unlink()
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-qm", "cp01 agent rule")

    rows = {r["path"]: r for r in freedom.unit_lines(tmp_path, parent, "HEAD", JAVA, WIRING)}
    assert set(rows) == {JAVA + "a/Old.java", JAVA + "a/New.java", JAVA + "b/Moved.java",
                         JAVA + "a/Gone.java", WIRING + "owners.POST.yml", "src/main/resources/openapi.yml"}
    gone = rows[JAVA + "a/Gone.java"]
    assert (gone["status"], gone["added"], gone["removed"]) == ("D", 0, 3)
    old, new, moved = rows[JAVA + "a/Old.java"], rows[JAVA + "a/New.java"], rows[JAVA + "b/Moved.java"]
    assert (old["status"], old["added"], old["removed"], old["kind"]) == ("M", 2, 1, "java")
    assert (new["status"], new["added"], new["removed"]) == ("A", 2, 0)
    assert (moved["status"], moved["before"], moved["added"], moved["removed"]) == ("R", JAVA + "a/Moved.java", 0, 0)
    assert rows[WIRING + "owners.POST.yml"]["kind"] == "wiring"
    assert rows["src/main/resources/openapi.yml"]["kind"] == "other"


def _unit(**kw):
    row = {f: 0 for f in freedom.UNIT_FIELDS[6:]}
    row.update({"cp": 1, "problem": "p", "type": "additive"}, **kw)
    return row


def test_chain_measures_count_wiring_with_java():
    units = [
        _unit(java_added_new=10, java_files_new=1, wiring_added_existing=2, wiring_removed_existing=1,
              wiring_files_existing=1, pos_new_class=8),
        _unit(type="mutative", java_added_existing=6, java_removed_existing=3, java_removed_deleted=2,
              java_files_existing=1,
              pos_existing_method=6, methods_opened=1, methods_edited=1, placements_existing_class=2, forced=1,
              handed=1, forced_or_handed=2),
    ]
    files = {"born": Counter({"A.java": 10}), "later": Counter({"owners.POST.yml": 2, "B.java": 6})}
    m = freedom.chain_measures(units, files)
    assert m["added"] == 9 and m["removed"] == 2 and m["removed_java"] == 1.5 and m["removed_wiring"] == 0.5
    assert m["removed_deleted"] == 1 and m["removed_in_place"] == 1
    assert m["removed_per_added"] == 4 / 18 and m["removed_in_place_per_added"] == 2 / 18
    assert m["removed_additive"] == 1 and m["removed_mutative"] == 3 and m["additive_disturbing"] == 1
    assert m["into_existing"] == 8 / 18 and m["wiring_touched"] == 0.5 and m["files_opened"] == 1
    assert m["pos_new_class"] == 8 / 14 and m["pos_existing_method"] == 6 / 14
    assert m["forced"] == 0.5 and m["forced_or_handed"] == 1 and m["forced_necessity"] == 0
    assert m["top1"] == 10 / 18 and m["top3"] == 1 and m["top3_later"] == 1 and m["files"] == 3


def test_difference_is_first_minus_second_with_an_interval_around_it():
    d = freedom.difference([4.0, 5.0, 6.0], [1.0, 2.0, 3.0], 500, np.random.default_rng(0))
    assert d["diff"] == 3 and d["lo"] <= 3 <= d["hi"] and d["lo"] > 0
    assert freedom.difference([], [1.0], 10, np.random.default_rng(0))["diff"] is None
