"""A measurement that stops resumes after the last stage it finished (17 December 2026: apache/hive was
stopped by the machine running out of memory after 20 hours, and the run started again from nothing)."""

import json
import subprocess
from collections import namedtuple
from pathlib import Path

import pytest

from placement_choice import measure, progress, tools


def _git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout.strip()


def _repo(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "t@t")
    _git(repo, "config", "user.name", "t")
    shas = []
    for n, body in enumerate(["class A {}\n", "class A { int x; }\n", "class A { int x; int y; }\n"]):
        (repo / "src").mkdir(exist_ok=True)
        (repo / "src" / "A.java").write_text(body)
        if n == 1:
            (repo / "src" / "B.java").write_text("class B {}\n")
        _git(repo, "add", "-A")
        _git(repo, "commit", "-q", "-m", f"c{n}")
        shas.append(_git(repo, "rev-parse", "HEAD"))
    units = [measure.Unit(1, shas[1], shas[0]), measure.Unit(2, shas[2], shas[1])]
    return repo, units


class _Fake:
    """The Java tools, counted; ``fail`` makes one of them stop the run once."""

    def __init__(self, monkeypatch, fail=None):
        self.calls = {"refactorings": 0, "pull": 0, "places": 0, "shape": 0, "ck": 0, "pmd": 0}
        self.fail = fail

        def listed(listing):
            return [l.split("\t")[0] for l in Path(listing).read_text().splitlines() if l.strip()]

        def run(name):
            self.calls[name] += 1
            if self.fail == name:
                self.fail = None
                raise RuntimeError(f"{name} stopped")

        def refactorings(repo, units, out):
            run("refactorings")
            out.write_text("")

        def pull(manifest_path, hints, out):
            run("pull")
            out.write_text("")

        def places(listing, out):
            run("places")
            out.write_text("".join(json.dumps({"unit": u, "path": "src/A.java", "classes": []}) + "\n"
                                   for u in listed(listing)))

        def shape(listing, out):
            run("shape")
            out.write_text("")

        def ck_many(trees, workers=4):
            run("ck")
            return {u: {("src/A.java", "A"): {"ck_cbo": 1.0}} for u in trees}

        def pmd_many(trees):
            run("pmd")
            return {u: {} for u in trees}

        for name, f in (("refactorings", refactorings), ("pull", pull), ("places", places), ("shape", shape),
                        ("ck_many", ck_many), ("pmd_many", pmd_many)):
            monkeypatch.setattr(tools, name, f)


@pytest.fixture(autouse=True)
def _quiet_timings(monkeypatch, tmp_path):
    monkeypatch.setattr(progress, "TIMINGS", tmp_path / "timings.json")


def _measure(repo, units, work, out):
    return measure.measure(repo, units, work, out, root=".", keep=tools.production, full=False,
                           metrics_at={2}, ck_workers=1)


def _tables(out):
    return {p.name: p.read_text() for p in sorted(out.iterdir()) if p.suffix in (".csv", ".json")}


@pytest.mark.parametrize("stopped_in, rerun", [
    ("pull", {"refactorings", "pull", "places", "shape", "ck", "pmd"}),
    ("places", {"places", "shape", "ck", "pmd"}),
    ("shape", {"shape", "ck", "pmd"}),
    ("ck", {"ck", "pmd"}),
])
def test_a_stopped_run_resumes_after_its_last_finished_stage(monkeypatch, tmp_path, stopped_in, rerun):
    repo, units = _repo(tmp_path)
    clean = _Fake(monkeypatch)
    _measure(repo, units, tmp_path / "w0", tmp_path / "o0")
    want = _tables(tmp_path / "o0")

    fake = _Fake(monkeypatch, fail=stopped_in)
    with pytest.raises(RuntimeError):
        _measure(repo, units, tmp_path / "w", tmp_path / "o")
    before = dict(fake.calls)
    counts = _measure(repo, units, tmp_path / "w", tmp_path / "o")
    again = {k for k in fake.calls if fake.calls[k] > before[k]}
    assert again == rerun
    assert _tables(tmp_path / "o") == want
    kept = {"pull": set(), "places": {"instrument"}, "shape": {"instrument", "places"},
            "ck": {"instrument", "places", "shape"}}[stopped_in]
    assert set(counts["resumed"]) == kept
    assert clean.calls  # the clean run's tools were the fakes too


def test_a_folder_from_other_inputs_is_cleared(monkeypatch, tmp_path):
    repo, units = _repo(tmp_path)
    fake = _Fake(monkeypatch, fail="ck")
    with pytest.raises(RuntimeError):
        _measure(repo, units, tmp_path / "w", tmp_path / "o")
    (tmp_path / "w" / "stray").write_text("x")
    before = dict(fake.calls)
    counts = measure.measure(repo, units, tmp_path / "w", tmp_path / "o", root=".", keep=tools.production,
                             full=False, metrics_at={1, 2}, ck_workers=1)      # other trees for CK
    assert all(fake.calls[k] == before[k] + 1 for k in ("refactorings", "pull", "places", "shape"))
    assert counts["resumed"] == {}
    assert not (tmp_path / "w" / "stray").exists()


def test_java_files_skip_a_directory_named_like_one(tmp_path):
    (tmp_path / "odd.java").mkdir()
    (tmp_path / "odd.java" / "In.java").write_text("class In {}\n")
    (tmp_path / "A.java").write_text("class A {}\n")
    assert [p.relative_to(tmp_path).as_posix() for p in tools.java_files(tmp_path)] == ["A.java", "odd.java/In.java"]


def test_prune_leaves_a_directory_named_like_a_java_file(tmp_path):
    t = measure.Trees.__new__(measure.Trees)
    t.keep = lambda p: p.startswith("keep/")
    (tmp_path / "x.java").mkdir()
    (tmp_path / "x.java" / "Gone.java").write_text("")
    (tmp_path / "keep").mkdir()
    (tmp_path / "keep" / "Kept.java").write_text("")
    t._prune(tmp_path)
    assert (tmp_path / "keep" / "Kept.java").exists() and not (tmp_path / "x.java" / "Gone.java").exists()


def test_make_room_clears_other_stopped_folders_oldest_first(monkeypatch, tmp_path):
    import os
    base = tmp_path / "history"
    for k, name in enumerate(["old", "newer", "current"]):
        (base / name).mkdir(parents=True)
        os.utime(base / name, (1000 + k, 1000 + k))
    free = {"gb": 40}
    Usage = namedtuple("Usage", "total used free")

    def usage(_):
        return Usage(0, 0, free["gb"] * 2**30)

    real_rmtree = measure.shutil.rmtree

    def rmtree(d, ignore_errors=False):
        free["gb"] += 70
        real_rmtree(d, ignore_errors=ignore_errors)

    monkeypatch.setattr(measure.shutil, "disk_usage", usage)
    monkeypatch.setattr(measure.shutil, "rmtree", rmtree)
    measure.make_room(base / "current", need_gb=100)
    assert sorted(p.name for p in base.iterdir()) == ["current", "newer"]


def test_make_room_leaves_a_folder_another_worker_is_measuring(monkeypatch, tmp_path):
    import os
    base = tmp_path / "history"
    for name in ("busy", "stale", "current"):
        (base / name).mkdir(parents=True)
    (base / "busy.pid").write_text(f"{os.getpid()}\n")          # a live process: in use
    (base / "stale.pid").write_text("999999999\n")               # no such process: a run that died
    Usage = namedtuple("Usage", "total used free")
    monkeypatch.setattr(measure.shutil, "disk_usage", lambda _: Usage(0, 0, 0))
    measure.make_room(base / "current", need_gb=100)
    assert sorted(p.name for p in base.iterdir() if p.is_dir()) == ["busy", "current"]


def test_ck_and_pmd_results_come_back_as_saved(tmp_path):
    ck_at = {"cp1": {("a/A.java", "A"): {"ck_cbo": 2.0, "ck_tcc": None}}, "cp2": None, "cp3": {}}
    pmd_at = {"cp1": {("a/A.java", "A"): {"pmd_god_class": True, "pmd_data_class": False}}, "cp2": {}, "cp3": {}}
    measure.save_quality(tmp_path / "q.json", ck_at, pmd_at)
    assert measure.load_quality(tmp_path / "q.json") == (ck_at, pmd_at)
    measure.save_quality(tmp_path / "q.json", ck_at, None)
    assert measure.load_quality(tmp_path / "q.json") == (ck_at, None)


# ---- anonymous classes (17 December 2026: apache/hive's re-placements; PLAN.md §11 row 28)

_BEFORE = """package p;
class Outer {
    int count;
    void wire() {
        register(new Runnable() { public void run() { System.out.println("first handler here"); count++; } });
        register(new Runnable() { public void run() { System.out.println("second handler here"); count--; } });
        register(new Runnable() { public void run() { System.out.println("third handler here"); count = 0; } });
    }
    void register(Runnable r) { r.run(); }
}
"""
_AFTER = """package p;
class Outer {
    int count;
    void wire() {
        register(new Runnable() { public void run() { System.out.println("first handler here"); count++; } });
        register(new Runnable() { public void run() { System.out.println("inserted handler now"); count += 7; } });
        register(new Runnable() { public void run() { System.out.println("second handler here"); count--; } });
        register(new Runnable() { public void run() { System.out.println("third handler here"); count = 0;
            System.out.println("a line added to the third"); } });
    }
    void register(Runnable r) { r.run(); }
}
"""


@pytest.mark.skipif(not (measure.paths.ROOT / "instrument" / "classes" / "Pull.class").exists(),
                    reason="the instrument is not compiled (step01)")
def test_anonymous_classes_of_one_kind_are_paired_by_their_text(tmp_path):
    (tmp_path / "b").mkdir(); (tmp_path / "a").mkdir()
    (tmp_path / "b" / "Outer.java").write_text(_BEFORE)
    (tmp_path / "a" / "Outer.java").write_text(_AFTER)
    m = tmp_path / "manifest.tsv"
    m.write_text(f"cp1\tsrc/p/Outer.java\t{tmp_path / 'b' / 'Outer.java'}\t{tmp_path / 'a' / 'Outer.java'}\tsrc/p/Outer.java\n")
    h = tmp_path / "hints.tsv"
    h.write_text("\n")
    out = tmp_path / "pull.jsonl"
    tools.pull(m, h, out)
    hosts = [r for r in tools.jsonl(out) if r["kind"] == "host"]
    runs = [r for r in hosts if r["name"] == "run"]
    new = [r for r in runs if r["host_new"]]
    assert len(new) == 1 and new[0]["moved_rm"] + new[0]["moved_text"] == 0     # the inserted one: new code
    changed = [r for r in runs if not r["host_new"]]
    assert len(changed) == 1 and changed[0]["added"] == 1                         # the third: one line added
    assert changed[0]["moved_rm"] + changed[0]["moved_text"] == 0
    assert all(not r["class_new"] for r in runs)


def test_an_anonymous_class_is_folded_into_the_class_around_it():
    assert measure.class_key("src/p/Outer.java", "Outer.new Runnable") == "src/p/Outer"
    assert measure.class_key("src/p/Outer.java", "Outer.Inner.new Visitor") == "src/p/Outer.Inner"
    assert measure.class_key("src/p/Outer.java", "Outer$Inner") == "src/p/Outer.Inner"
    assert measure.simple("Outer.new Runnable") == "Outer"


@pytest.mark.skipif(not (measure.paths.ROOT / "instrument" / "classes" / "Pull.class").exists(),
                    reason="the instrument is not compiled (step01)")
def test_enum_constant_bodies_are_paired_by_their_text(tmp_path):
    before = """package p;
enum Kind {
    INT { boolean check(String s) { return s.matches("[0-9]+ digits only"); } },
    TEXT { boolean check(String s) { return s.length() < 4000 && !s.isEmpty(); } };
    abstract boolean check(String s);
}
"""
    after = before.replace('return s.length() < 4000 && !s.isEmpty(); }',
                           'String t = s.strip();\n            return t.length() < 4000 && !s.isEmpty(); }')
    (tmp_path / "b").mkdir(); (tmp_path / "a").mkdir()
    (tmp_path / "b" / "Kind.java").write_text(before)
    (tmp_path / "a" / "Kind.java").write_text(after)
    m = tmp_path / "manifest.tsv"
    m.write_text(f"cp1\tsrc/p/Kind.java\t{tmp_path / 'b' / 'Kind.java'}\t{tmp_path / 'a' / 'Kind.java'}\tsrc/p/Kind.java\n")
    (tmp_path / "hints.tsv").write_text("\n")
    tools.pull(m, tmp_path / "hints.tsv", tmp_path / "pull.jsonl")
    hosts = [r for r in tools.jsonl(tmp_path / "pull.jsonl") if r["kind"] == "host"]
    assert [(r["host_new"], r["moved_rm"] + r["moved_text"]) for r in hosts] == [(False, 0)]
    assert not [r for r in tools.jsonl(tmp_path / "pull.jsonl") if r["kind"] == "removed"]


# ---- paths with non-ASCII characters (17 December 2026: zaiyunduan123/Java-Summarize's 集合类)

def test_a_non_ascii_path_is_read_as_it_is(tmp_path):
    from placement_choice import gitio
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q"); _git(repo, "config", "user.email", "t@t"); _git(repo, "config", "user.name", "t")
    (repo / "README").write_text("x\n")
    _git(repo, "add", "-A"); _git(repo, "commit", "-q", "-m", "c0")
    d = repo / "src" / "集合类"
    d.mkdir(parents=True)
    (d / "Collections.java").write_text("class Collections {\n  int size() {\n    return 1;\n  }\n}\n")
    _git(repo, "add", "-A"); _git(repo, "commit", "-q", "-m", "c1")
    c0, c1 = _git(repo, "rev-parse", "HEAD~1"), _git(repo, "rev-parse", "HEAD")
    path = "src/集合类/Collections.java"
    assert gitio.ls(repo, c1) == ["README", path]
    assert measure.changed(repo, c0, c1, ".", tools.production) == [(None, path)]
    units = measure.history_units(repo)
    assert [u.commit for u in units] == [c1]           # counted as a change to production Java
    gitio.materialise_many(repo, c1, [path], tmp_path / "out")
    assert (tmp_path / "out" / path).read_text().startswith("class Collections")


def test_a_path_git_still_quotes_is_unquoted():
    from placement_choice import gitio
    assert gitio.unquote('"src/a\\"b/\\351\\233\\206.java"') == 'src/a"b/集.java'
    assert gitio.unquote('"tab\\there.java"') == "tab\there.java"
    assert gitio.unquote("plain/集合类/A.java") == "plain/集合类/A.java"


# ---- the members of other classes a placement uses (PLAN.md §11 row 29)

_SHOP_BEFORE = """package p;
class Shop {
    private OrderRepo repo;
    private int count;
    int size() { return count; }
}
"""
_SHOP_AFTER = """package p;
import java.util.List;
class Shop {
    private OrderRepo repo;
    private int count;
    int size() { return count; }
    double total(Order order, List<Item> items) {
        double t = order.total() + order.discount;
        for (Item i : items) { t += i.price(); }
        this.repo.save(order);
        count = count + size();
        String s = Format.money(t) + java.util.Locale.US + Kind.TEXT + Shop.NAME;
        java.util.Collections.sort(items);
        return t;
    }
}
"""


@pytest.mark.skipif(not (measure.paths.ROOT / "instrument" / "classes" / "Pull.class").exists(),
                    reason="the instrument is not compiled (step01)")
def test_a_placement_says_which_members_of_other_classes_it_uses(tmp_path):
    (tmp_path / "b").mkdir(); (tmp_path / "a").mkdir()
    (tmp_path / "b" / "Shop.java").write_text(_SHOP_BEFORE)
    (tmp_path / "a" / "Shop.java").write_text(_SHOP_AFTER)
    m = tmp_path / "manifest.tsv"
    m.write_text(f"cp1\tsrc/p/Shop.java\t{tmp_path / 'b' / 'Shop.java'}\t{tmp_path / 'a' / 'Shop.java'}\tsrc/p/Shop.java\n")
    (tmp_path / "hints.tsv").write_text("\n")
    tools.pull(m, tmp_path / "hints.tsv", tmp_path / "pull.jsonl")
    records = tools.jsonl(tmp_path / "pull.jsonl")
    places = {f"src/p/{n}.java": {"classes": [{"name": n}]} for n in ("Shop", "Order", "OrderRepo", "Item", "Format", "Kind")}
    rows = measure.placement_rows(records, {"cp1": places}, {})
    row = next(r for r in rows if r["signature"].startswith("total("))
    # libraries (List, Locale, Collections) and the class's own members are not foreign
    assert row["foreign"].split() == ["Format#money()", "Item#price()", "Kind#TEXT", "Order#discount",
                                      "Order#total()", "OrderRepo#save()"]
    assert (row["foreign_members"], row["foreign_classes"]) == (6, 5)
    assert row["binding_class"] == 3                   # its own: count, repo, size()


# ---- test folders and renamed paths (17 December 2026: gabrielemariotti/changeloglib, package it.gmariotti)

def test_a_package_named_it_is_production_and_src_it_is_a_test_folder():
    assert tools.production("ChangeLogDemo/src/main/java/it/gmariotti/changelog/Utils.java")
    assert tools.production("src/main/java/com/x/A.java")
    for p in ("src/it/java/FooIT.java", "module/src/test/java/A.java", "tests/A.java", "app/src/androidTest/A.java"):
        assert not tools.production(p), p


def test_a_renamed_path_is_read_whole():
    assert tools.renamed_to("src/{changelibs => changelog}/demo/U.java") == "src/changelog/demo/U.java"
    assert tools.renamed_to("a/{ => b}/C.java") == "a/b/C.java"
    assert tools.renamed_to("a/{b => }/C.java") == "a/C.java"
    assert tools.renamed_to("Old.java => New.java") == "New.java"
    assert tools.renamed_to("plain/A.java") == "plain/A.java"
    assert not tools.production(tools.renamed_to("src/{main => test}/java/A.java"))   # moved into tests


def test_a_commit_renaming_into_a_test_folder_is_not_counted(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q"); _git(repo, "config", "user.email", "t@t"); _git(repo, "config", "user.name", "t")
    (repo / "README").write_text("x\n")
    _git(repo, "add", "-A"); _git(repo, "commit", "-q", "-m", "root")      # a unit needs a parent
    (repo / "src" / "main" / "java").mkdir(parents=True)
    body = "class A {\n" + "".join(f"  int f{i}() {{ return {i}; }}\n" for i in range(30)) + "}\n"
    (repo / "src" / "main" / "java" / "A.java").write_text(body)
    _git(repo, "add", "-A"); _git(repo, "commit", "-q", "-m", "c0")
    (repo / "src" / "test" / "java").mkdir(parents=True)
    _git(repo, "mv", "src/main/java/A.java", "src/test/java/A.java")
    (repo / "src" / "test" / "java" / "A.java").write_text(body.replace("return 3;", "return 33;"))
    _git(repo, "add", "-A"); _git(repo, "commit", "-q", "-m", "c1")
    assert [u.label for u in measure.history_units(repo)] == [_git(repo, "rev-parse", "HEAD~1")[:12]]
