"""Measurement of one chain or history (PLAN.md §7; CLAUDE.md phase 0, item 4).

A **unit** is a checkpoint of a chain or a commit of a history. For each unit the change (parent to
commit, production Java) goes through the instrument, with RefactoringMiner's findings as hints so
moved and renamed code is set apart; the tree before the unit is read for its classes. The tables:

- ``placements.csv``: one row per host (method) a unit placed code in: its class, the positions
  added, moved and removed, edits, whether its lines are new (both rules of §3), forced (no other
  class could hold the code), and the class members the code bound to.
- ``classes.csv``: every class in the tree before each unit, with size (positions of its methods'
  bodies), shape S1 to S5, coupling and cohesion (CK), PMD's GodClass and DataClass. Rows are intervals: the values hold for the trees before units ``cp_from`` to
  ``cp_to`` (so a long history does not repeat a class that did not change).
  Beside them the class's raw declarations (PLAN.md §11 row 31, ``declarations``).
- ``sinew.csv``: per class and unit that changed it, its sinew after the unit (re-use beyond chance
  over the members its changes bound, cores.py), its cores, veins and kind, and how many units
  changed it (the change-frequency hotspot).
- ``units.csv``: per unit its commit and problem labels (chains: type, mutates). Handlers are not
  read (PLAN.md §3, §11 row 7).

The class key is the class's package directory and name (``dir/Type``), taken from its before path
and name when it existed, so a class that moves keeps its key.

    python -m placement_choice.measure chains --dataset NAME [--force]
    python -m placement_choice.measure history --dataset NAME [--force] [--workers N]
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

from . import chains, cores, gitio, lines, manifest, paths, registry, stream, tools
from .progress import Progress, phase

MEASURE_VERSION = 9          # 9: the raw declarations of each class and method (PLAN.md §11 row 31; Pull
                             #    VERSION 23): annotations, supertypes, kind of declaration, per class the
                             #    count of its methods by their annotations and their parameters'
                             # 8: a folder named ``it`` is a test folder only as ``src/it`` (it is
                             #    Italy's package root); renamed paths read whole when commits are chosen
                             # 7: paths with non-ASCII characters read as they are (git quoted them);
                             #    the members of other application classes each host's code uses (foreign)
                             # 6: an anonymous class folded into the class around it (class_key), and
                             #    methods sharing a type and signature paired by their text (Pull VERSION 21)
                             # 5: the per-unit streams (places, shape, pull, refactorings) are read one
                             #    unit at a time, so a long history is never held whole; and
                             #    choice_class reads the tree before the unit (histories), not the final tree
                             # 2: the encapsulation and link weight of each class (H10), bystanders;
                             # 3: sinew from re-use against chance (cores.py), handlers no longer read
                             # 4: forced read ignoring injection (a field is a field), what held the code
                             #    and the injected parameters it used set beside it (PLAN.md §11 row 11);
                             #    breakups.csv and fix commits, the outside measures of a black hole (row 12)
REPLACEMENT_SHARE = 0.5       # a host whose added positions are at least half moved code is a re-placement
STUCK = ("not_slimmable", "slimmable_with_record")
OUT = paths.RESULTS / "measure"


@dataclass
class Unit:
    n: int
    commit: str
    parent: str
    label: str = ""
    noop: bool = False
    date: str = ""
    extra: dict = field(default_factory=dict)

    @property
    def tag(self) -> str:
        return f"cp{self.n}"


_ANONYMOUS = re.compile(r"\.new .*$")


def named(type_: str | None) -> str:
    """The named class a method's code is in: an anonymous class (the instrument's ``Outer.new X``) is
    folded into the class around it, whose file it lives in and whose fields it uses; nobody can choose
    it by name as the place for code (PLAN.md §11 row 28)."""
    return _ANONYMOUS.sub("", (type_ or "").replace("$", "."))


def class_key(path: str | None, type_: str | None) -> str:
    return f"{os.path.dirname(path or '')}/{named(type_)}"


def simple(type_: str | None) -> str:
    return named(type_).split(".")[-1]


def gini(xs: list[float]) -> float:
    xs = sorted(x for x in xs if x > 0)
    n = len(xs)
    if n <= 1:
        return 0.0
    return sum((2 * i - n - 1) * x for i, x in enumerate(xs, start=1)) / (n * sum(xs))


def write_csv(path: Path, rows: list[dict], fields: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = fields or (list(rows[0]) if rows else [])
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


# ---------------------------------------------------------------- the change of each unit

def changed(repo: Path, a: str, b: str, root: str, keep) -> list[tuple[str | None, str | None]]:
    pairs = []
    args = ["diff", "--name-status", "-M", a, b] + (["--", root] if root not in ("", ".") else [])
    for line in gitio.git(repo, *args).splitlines():
        status, *names = line.split("\t")
        parts = [status] + [gitio.unquote(x) for x in names]
        status = parts[0]
        if status.startswith("R"):
            old, new = parts[1], parts[2]
        elif status == "A":
            old, new = None, parts[1]
        elif status == "D":
            old, new = parts[1], None
        else:
            old = new = parts[1]
        if keep(new or old):
            pairs.append((old, new))
    return pairs


def instrument_changes(repo: Path, units: list[Unit], root: str, keep, work: Path,
                       wiring_root: str | None) -> tuple[Path, list[dict]]:
    """The instrument over every unit's change, with RefactoringMiner's hints. The refactorings are
    streamed once to write the hints and keep only the breakups (small); the pull is left in its
    JSONL for the per-unit pass. Returns ``pull.jsonl`` and the breakup rows."""
    manifest_path = work / "manifest.tsv"
    n_rows = 0
    with manifest_path.open("w", encoding="utf-8") as mf:
        for u in units:
            if u.noop:
                continue
            pairs = changed(repo, u.parent, u.commit, root, keep)
            gitio.materialise_many(repo, u.parent, [o for o, _ in pairs if o], work / u.tag / "before")
            gitio.materialise_many(repo, u.commit, [n for _, n in pairs if n], work / u.tag / "after")
            for old, new in pairs:
                before = str(work / u.tag / "before" / old) if old else "-"
                after = str(work / u.tag / "after" / new) if new else "-"
                mf.write(f"{u.tag}\t{new or old}\t{before}\t{after}\t{old or '-'}\n")
                n_rows += 1
    if not n_rows:
        manifest_path.write_text("\n")            # the old empty join's blank line
    ref_path = work / "refactorings.jsonl"
    tools.refactorings(repo, [(u.tag, u.commit) for u in units if not u.noop], ref_path)
    hints_path = work / "hints.tsv"
    n_hints = 0
    with hints_path.open("w", encoding="utf-8") as hf:
        for _, found in tools.grouped_jsonl(ref_path):
            for f in found:
                for h in tools.hints(f):
                    hf.write(h + "\n")
                    n_hints += 1
        if wiring_root:
            for u in units:
                if not u.noop:
                    for t in sorted(chains.wired_types(repo, u.commit, wiring_root)):
                        hf.write(f"{u.tag}\tinjected\t{t}\n")
                        n_hints += 1
        if not n_hints:
            hf.write("\n")
    pull_path = work / "pull.jsonl"
    tools.pull(manifest_path, hints_path, pull_path)
    return pull_path, breakups_of(ref_path)


def breakups_of(ref_path: Path) -> list[dict]:
    """The breakup rows of every unit's refactorings, in unit order (read again when the instrument's
    stage is resumed)."""
    rows = []
    for _, found in tools.grouped_jsonl(ref_path):
        for f in found:
            rows.extend(breakup_rows([f]))
    return rows


# ---------------------------------------------------------------- outside measures of a black hole

#: RefactoringMiner's refactorings that take code out of a class: the class is being broken up.
BREAKUPS = ("Extract Class", "Extract Subclass", "Extract Superclass", "Move Method", "Move And Rename Method",
            "Extract And Move Method", "Move Attribute", "Move And Rename Attribute")
BREAKUP_FIELDS = ["cp", "cls", "kind"]
#: A commit that says it fixes something (the usual reading of commit messages: noisy, and said so).
FIX = re.compile(r"\b(?:fix(?:e[sd]|ing)?|bug(?:s|fix(?:es)?)?|defects?|faults?|regressions?|hotfix(?:es)?)\b"
                 r"|\b(?:close[sd]?|resolve[sd]?)\s+#\d+", re.I)


def breakup_rows(found: list[dict]) -> list[dict]:
    """Per unit and class: each refactoring that took code out of the class (PLAN.md §11 row 12). The
    class is the one its file is named for (the file the code left), so an inner class counts with
    its outer one."""
    rows = []
    for f in found:
        for r in f.get("refactorings", []):
            if r["type"] not in BREAKUPS:
                continue
            for path in sorted({l["filePath"] for l in r["leftSideLocations"] if tools.production(l["filePath"])}):
                rows.append({"cp": int(f["unit"][2:]), "cls": class_key(path, Path(path).stem), "kind": r["type"]})
    return rows


# ---------------------------------------------------------------- the tree before each unit

class _Groups:
    """One JSONL file's records, one unit at a time. The Java tools write a unit's records before the
    next; a unit that comes before the one asked for means the files and the unit list disagree."""

    def __init__(self, path: Path):
        self.path = path
        self._it = tools.grouped_jsonl(path)
        self._cur = next(self._it, None)

    def take(self, tag: str) -> list[dict]:
        records = []
        while self._cur is not None and self._cur[0] == tag:
            records.extend(self._cur[1])
            self._cur = next(self._it, None)
        if self._cur is not None and int(self._cur[0][2:]) < int(tag[2:]):
            raise ValueError(f"{self.path}: unit {self._cur[0]} before {tag}")
        return records

    def done(self) -> None:
        if self._cur is not None:
            raise ValueError(f"{self.path}: unit {self._cur[0]} was not read")


class Trees:
    """The tree before each unit: its files' classes and methods (``Pull --places``) and their shape
    (``Pull --shape``). ``full``: each tree extracted whole (chains). Otherwise one running tree,
    updated by the files that differ between one unit's parent and the next (histories), so a long
    history is read once and not once per commit."""

    def __init__(self, repo: Path, units: list[Unit], root: str, keep, work: Path, full: bool,
                 wiring_root: str | None, stages: "Stages | None" = None):
        self.repo, self.root, self.keep, self.work, self.full = repo, root, keep, work, full
        self.units = [u for u in units if not u.noop]
        listing, shapes = [], []
        self.removed: dict[str, list[str]] = {}
        # Resumed with both Java passes done, the trees on disk are those they read: only the files
        # each unit removes are worked out again (git), nothing is written.
        write = stages is None or not (stages.done("places") and stages.done("shape"))
        prev = None
        for u in self.units:
            d = work / u.tag / ("prior" if full else "delta")
            if write and d.exists():
                shutil.rmtree(d)                 # a tree half written by a run that stopped
            if full:
                if write:
                    gitio.extract(repo, u.parent, root if root not in ("", ".") else "", d)
                    self._prune(d)
                gone = []
            elif prev is None:
                if write:
                    ps = [p for p in gitio.ls(repo, u.parent) if keep(p)]
                    gitio.materialise_many(repo, u.parent, ps, d)
                gone = []
            elif prev == u.parent:
                gone = []
            else:
                pairs = changed(repo, prev, u.parent, root, keep)
                if write:
                    gitio.materialise_many(repo, u.parent, [n for _, n in pairs if n], d)
                gone = [o for o, n in pairs if o and o != n]
            d.mkdir(parents=True, exist_ok=True)     # a unit whose tree did not change has an empty delta
            self.removed[u.tag] = gone
            injected = ",".join(sorted(chains.wired_types(repo, u.parent, wiring_root))) if wiring_root else ""
            listing.append(f"{u.tag}\t{d}")
            shapes.append(f"{u.tag}\t{d}\t{injected or '-'}")
            prev = u.parent
        (work / "places.tsv").write_text("\n".join(listing) + "\n", encoding="utf-8")
        (work / "shape.tsv").write_text("\n".join(shapes) + "\n", encoding="utf-8")
        self.places_path = work / "places.jsonl"
        self.shape_path = work / "shape.jsonl"
        for name, run, path in (("places", tools.places, self.places_path), ("shape", tools.shape, self.shape_path)):
            if stages is not None and stages.done(name):
                continue
            path.unlink(missing_ok=True)
            run(work / f"{name}.tsv", path)
            if stages is not None:
                stages.mark(name)

    def _prune(self, d: Path) -> None:
        for p in tools.java_files(d):
            if not self.keep(str(p.relative_to(d))):
                p.unlink()

    def walk(self):
        """(unit, places by path, shape records by path) per unit. For histories the same running dicts
        are yielded each unit and updated in place: the consumer must use them before asking for the
        next unit (``measure`` does, and keeps no reference). For chains each unit's whole tree is its
        own."""
        places_in = _Groups(self.places_path)
        shapes_in = _Groups(self.shape_path)
        places: dict[str, dict] = {}
        shapes: dict[str, list[dict]] = {}
        for u in self.units:
            delta = {r["path"]: r for r in places_in.take(u.tag) if "path" in r}
            delta_shapes: dict[str, list[dict]] = {}
            for r in shapes_in.take(u.tag):
                if r.get("kind") == "shape":
                    delta_shapes.setdefault(r["path"], []).append(r)
            if self.full:
                places, shapes = delta, delta_shapes
            else:
                for p in self.removed[u.tag]:
                    places.pop(p, None)
                    shapes.pop(p, None)
                for p in delta:
                    shapes.pop(p, None)          # a file that changed is replaced whole
                places.update(delta)
                shapes.update(delta_shapes)
            yield u, places, shapes
        places_in.done()
        shapes_in.done()


# ---------------------------------------------------------------- shape S1 to S5, per class

_COGNITIVE: dict[str, float] = {}
_COGNITIVE_LIMIT = 200_000          # a long history must not keep every method body's hash


def cognitive(body: str) -> float:
    """Cognitive complexity (Campbell 2018) with the complexity-concentration study's code, cached
    by the method's text (bounded: the cache is cleared when it reaches the limit)."""
    h = hashlib.sha1(body.encode()).hexdigest()
    if h not in _COGNITIVE:
        if len(_COGNITIVE) >= _COGNITIVE_LIMIT:
            _COGNITIVE.clear()
        from complexity_concentration_study import cognitive as cc
        _COGNITIVE[h] = cc.analyze(body, "java")[0]
    return _COGNITIVE[h]


def method_cognitive(r: dict, text_of) -> float:
    if "cognitive" not in r:
        src = text_of(r["unit"], r["path"])
        r["cognitive"] = cognitive("\n".join(src[r["decl_line"] - 1:r["end_line"]])) if src else 0.0
    return r["cognitive"]


def class_shape(shapes: dict[str, list[dict]], text_of) -> dict[str, dict]:
    """Per class key in a tree: size and S1 to S5.

    - size: positions of its methods' bodies (a force, mass of code: D1); methods; largest share
    - S1 long: methods at or above SinewSlim's trigger (26 code lines)
    - S2 not slimmable: methods SinewSlim assesses ``not_slimmable`` or ``slimmable_with_record``
    - S3 junction: methods passing on more arguments than they take (out - in > 0)
    - S4 complexity outlier: methods whose cognitive complexity's modified z-score over the whole tree
      is at least 3.5 (the complexity-concentration study's constant); and the class's largest z
    - S5: the Gini of the class's methods' positions
    """
    from complexity_concentration_study.extract import OUTLIER_Z, modified_z_scale
    methods = [r for rs in shapes.values() for r in rs]
    cog = [method_cognitive(r, text_of) for r in methods]
    _, z = modified_z_scale(cog) if methods else (None, lambda x: 0.0)
    out: dict[str, dict] = {}
    for r, c in zip(methods, cog):
        k = class_key(r["path"], r["type"])
        o = out.setdefault(k, {"path": r["path"], "type": named(r["type"]), "methods": 0, "size": 0, "largest": 0,
                               "s1_long": 0, "s2_stuck": 0, "s3_junctions": 0, "s4_outliers": 0, "s4_max_z": 0.0,
                               "cognitive": 0.0, "_pos": []})
        zr = round(z(c), 4)
        o["methods"] += 1
        o["size"] += r["positions"]
        o["largest"] = max(o["largest"], r["positions"])
        o["s1_long"] += bool(r["long"])
        o["s2_stuck"] += r["status"] in STUCK
        o["s3_junctions"] += (r["out"] - r["in"]) > 0
        o["s4_outliers"] += zr >= OUTLIER_Z
        o["s4_max_z"] = max(o["s4_max_z"], zr)
        o["cognitive"] += c
        o["_pos"].append(r["positions"])
    for o in out.values():
        o["s5_gini"] = round(gini(o.pop("_pos")), 4)
        o["largest_share"] = round(o["largest"] / o["size"], 4) if o["size"] else 0.0
    return out


def coupling(places: dict[str, dict]) -> dict[str, dict]:
    """Per class key: calls out to other classes of the application and calls in from them, by the
    receiver type the source names (the instrument has no symbol solver: a call on an expression it
    cannot type is not counted)."""
    by_simple: dict[str, list[str]] = {}
    for p, f in places.items():
        for c in f.get("classes", []):
            by_simple.setdefault(simple(c["name"]), []).append(class_key(p, c["name"]))
    out = {k: {"calls_out": 0, "calls_in": 0} for ks in by_simple.values() for k in ks}
    for p, f in places.items():
        for m in f.get("methods", []):
            me = class_key(p, m["type"])
            for call in m.get("calls", []):
                recv = simple(call.rsplit("|", 2)[0].split("<")[0])
                targets = [t for t in by_simple.get(recv, []) if t != me]
                if targets and me in out:
                    out[me]["calls_out"] += 1
                    for t in targets:
                        out[t]["calls_in"] += 1
    return out


def encapsulation(places: dict[str, dict]) -> dict[str, dict]:
    """Per class key, what its encapsulation holds and how tightly it is linked (H10):

    - fields: every field (state, injected dependencies, constants); state_fields: those holding state
    - private_members: private fields and methods (what no other class can reach)
    - state_links: (method, state field) pairs where a method of the class uses its own state
    - link_weight: calls out + calls in (``coupling``) + state links
    """
    out: dict[str, dict] = {}
    for p, f in places.items():
        for c in f.get("classes", []):
            k = class_key(p, c["name"])
            fields = c.get("fields") or {}
            out[k] = {"fields": len(fields), "state_fields": len(c.get("state") or []),
                      "private_members": sum(1 for a in fields.values() if a == "private"), "state_links": 0,
                      "_state": set(c.get("state") or [])}
    for p, f in places.items():
        for m in f.get("methods", []):
            k = class_key(p, m["type"])
            if k in out:
                out[k]["private_members"] += m.get("access") == "private"
                out[k]["state_links"] += len(set(m.get("own") or []) & out[k]["_state"])
    for v in out.values():
        v.pop("_state")
    return out


def method_decl(annotations, param_annotations) -> str:
    """One method's raw declarations as a token (PLAN.md §11 row 31): its annotations and its
    parameters', each sorted and joined by ``+``, the two parted by ``|`` (``|`` alone: none)."""
    return "+".join(sorted(annotations or [])) + "|" + "+".join(sorted(param_annotations or []))


def declarations(places: dict[str, dict]) -> dict[str, dict]:
    """Per class key, the raw declarations row 31's role and kin are formed from, in Python
    (model/data.py), so the definition can change without measuring again: the class's kind of
    declaration, its own annotations and the types it extends or implements, and its methods counted
    by their declarations (``method_decl``), as ``token=count`` joined by ``;``. An anonymous class's
    methods count in the class around it (row 28)."""
    out: dict[str, dict] = {}
    for p, f in places.items():
        for c in f.get("classes", []):
            out[class_key(p, c["name"])] = {"decl": c.get("decl") or "", "annotations": " ".join(c.get("annotations") or []),
                                            "supers": " ".join(c.get("supers") or []), "_m": {}}
    for p, f in places.items():
        for m in f.get("methods", []):
            k = class_key(p, m["type"])
            if k in out:
                t = method_decl(m.get("annotations"), m.get("param_annotations"))
                out[k]["_m"][t] = out[k]["_m"].get(t, 0) + 1
    for v in out.values():
        v["method_decls"] = ";".join(f"{t}={n}" for t, n in sorted(v.pop("_m").items()))
    return out


# ---------------------------------------------------------------- forced: could another class hold it?

def choice_class(r: dict, members_field: list[str], injected: list[str], members_method: list[str],
                 places: dict[str, dict]) -> int | None:
    """The other classes in the tree before the unit that could hold this host's code (placement-
    gravity-study's ``choice_class``). Code bound to its class's own state, a constant or a method has
    no other class (0). Code bound only to injected dependencies could go to any class holding
    dependencies of all those types. None where the code is bound to no member of its class."""
    if not (members_field or members_method):
        return None
    own = bool(set(members_field) - set(injected) or members_method)
    if own:
        return 0
    ft = r.get("field_types", {})
    need = {ft[f] for f in injected if f in ft}
    if not need:
        return 0
    here = simple(r.get("before_type") or r["type"])
    return sum(1 for f in places.values() for c in f.get("classes", [])
               if simple(c["name"]) != here and need <= set(c.get("injected_types", [])))


def application_types(places: dict) -> set[str]:
    """The simple names of the classes in a tree (its places): the application's own types."""
    return {simple(c["name"]) for f in places.values() for c in f.get("classes", [])}


def placement_rows(records: list[dict], places_by_unit: dict[str, dict], intruded: dict) -> list[dict]:
    rows = []
    app: dict[str, set[str]] = {}
    for r in records:
        if r["kind"] != "host":
            continue
        runs = r["runs"]
        if r["unit"] not in app:
            app[r["unit"]] = application_types(places_by_unit.get(r["unit"], {}))
        here_ = simple(r.get("before_type") or r["type"])
        # the members of other classes of the application the code uses (PLAN.md §11 row 29): beside
        # binding_class (its own class's), the two sides of locality; libraries are left out
        foreign = sorted({v for x in runs for v in x.get("binding_foreign", [])
                          if v.split("#")[0] in app[r["unit"]] and v.split("#")[0] != here_})
        tf = sorted({v for x in runs for v in x["binding_field"]})
        ti = sorted({v for x in runs for v in x.get("binding_field_injected", [])})
        tc = sorted({v for x in runs for v in x["binding_class_method"]})
        tm = sorted({v for x in runs for v in x["binding_method"]})
        # bystanders: the fields of the class visible to the added code that it does not use (H10)
        visible = max((sum(x.get("vis_fields") or [0]) for x in runs), default=0)
        used = len({v for x in runs for v in x.get("need_field_names", [])})
        moved = r["moved_rm"] + r["moved_text"]
        replacement = r["added"] > 0 and moved / r["added"] >= REPLACEMENT_SHARE
        edits = sum(1 for x in runs if x["replaces"] > 0)
        placed = r["added"] > 0 and not replacement
        simple_new = placed and edits == 0 and r["removed"] == 0
        intrudes = bool(intruded.get((int(r["unit"][2:]), (r["path"], r["type"], r["signature"]))))
        cc = choice_class(r, tf, ti, tc, places_by_unit.get(r["unit"], {}))
        own = bool(set(tf) - set(ti) or tc)
        # the parameters the framework fills that the code used: read by the instrument only when
        # injected parameters are kept (binding_method_all), so they are the difference
        handed = {v for x in runs for v in x.get("binding_method_all", [])} - set(tm)
        existed = not r["class_new"]
        rows.append({
            "cp": int(r["unit"][2:]),
            "cls": class_key(r["before_path"], r["before_type"]) if existed and r["before_path"] else class_key(r["path"], r["type"]),
            "path": r["path"], "type": r["type"], "signature": r["signature"],
            "host_new": r["host_new"], "class_new": r["class_new"], "injected": r["injected"],
            "pre_positions": r["pre_positions"], "added": r["added"], "moved": moved, "removed": r["removed"],
            "edits": edits, "replacement": replacement, "placed": placed, "intrudes": intrudes,
            "new_lines_simple": simple_new, "new_lines": simple_new and not intrudes,
            # forced, ignoring injection (PLAN.md §11 row 11): the code binds a member of its class, a field
            # being a field however it was filled. Beside it: what held it (the class's own state or
            # methods, or only fields holding injected dependencies), whether no other class could have
            # held it (the reading before row 11), and the injected parameters it used (free: a parameter
            # is no member of the class).
            "choice_class": "" if cc is None else cc, "forced": cc is not None,
            "held_by": "own" if own else "injected" if cc is not None else "",
            "forced_necessity": cc == 0, "params_injected": len(handed),
            "binding_method": len(tm), "binding_class": len(tf) + len(tc),
            "members": " ".join(tf + [m + "()" for m in tc]),
            "fields_visible": visible, "bystanders": max(0, visible - used),
            "foreign_members": len(foreign), "foreign_classes": len({v.split("#")[0] for v in foreign}),
            "foreign": " ".join(foreign),
            # the raw declarations (PLAN.md §11 row 31): the receiving method's and its class's, after the
            # unit; the candidates' before it are in classes.csv
            "method_annotations": " ".join(r.get("method_annotations") or []),
            "param_annotations": " ".join(r.get("param_annotations") or []),
            "class_annotations": " ".join(r.get("class_annotations") or []),
            "class_supers": " ".join(r.get("class_supers") or []), "class_decl": r.get("class_decl") or "",
        })
    return rows


# ---------------------------------------------------------------- one chain or history

def fingerprint(units: list[Unit], root: str, keep, full: bool, wiring_root: str | None,
                metrics_at: set[int] | None) -> str:
    """What the resumable stages' outputs depend on: the units (commits), what is read of each tree,
    the measure's version, and the code that writes the stages: the Java tools (their jars and
    sources) and the Python that feeds them (tools, gitio, chains). A change to measure.py that
    changes what these stages write is a new MEASURE_VERSION, as it always was."""
    code = {}
    for f in (paths.ROOT / "instrument" / "Pull.java", paths.ROOT / "instrument" / "pmd-metrics.xml",
              paths.LIB / "officefloorslim.jar", paths.LIB / "ck.jar",
              Path(tools.__file__), Path(gitio.__file__), Path(chains.__file__)):
        code[f.name] = manifest.sha256(f) if f.is_file() else None
    src = paths.ROOT / "refactor" / "src"
    code["refactor/src"] = manifest.tree_hash(src) if src.exists() else None
    pmd = paths.LIB / "pmd"
    code["pmd"] = sorted(x.name for x in (pmd / "lib").glob("pmd-core-*.jar")) if pmd.exists() else None
    doc = {"measure_version": MEASURE_VERSION, "code": code, "root": root,
           "keep": getattr(keep, "__qualname__", repr(keep)), "full": full, "wiring_root": wiring_root,
           "metrics_at": None if metrics_at is None else sorted(metrics_at),
           "units": [[u.n, u.commit, u.parent, u.noop] for u in units]}
    return hashlib.sha256(json.dumps(doc, sort_keys=True).encode()).hexdigest()


class Stages:
    """The long stages of one measurement, kept in its working folder so a stopped run resumes.

    ``stages.json`` holds the fingerprint of what the stages read and, per stage finished, the study
    commit it ran at and when. A folder whose fingerprint differs (or has none) is cleared: nothing is
    reused that a different input or different code wrote. A stage is marked only after its output is
    whole, so a stage that was stopped part-way is run again from its start. What was reused is
    returned in ``resumed`` and goes into the manifest (CLAUDE.md rule 2)."""

    FILE = "stages.json"

    def __init__(self, work: Path, fp: str, label: str = "measure"):
        self.work, self.fp = work, fp
        old = None
        try:
            old = json.loads((work / self.FILE).read_text())
        except (OSError, ValueError):
            pass
        if old is not None and old.get("fingerprint") == fp and old.get("done"):
            self._done = dict(old["done"])
            print(f"[{label}] resuming: {', '.join(self._done)} kept from the run that stopped "
                  f"({', '.join(sorted({v['commit'][:9] for v in self._done.values()}))})", flush=True)
        else:
            if work.exists():
                shutil.rmtree(work)
            self._done = {}
        work.mkdir(parents=True, exist_ok=True)
        self.resumed = {k: dict(v) for k, v in self._done.items()}
        self._save()

    def done(self, stage: str) -> bool:
        return stage in self._done

    def mark(self, stage: str) -> None:
        c = manifest.commit()
        self._done[stage] = {"commit": c["commit"], "dirty": c["dirty"],
                             "finished_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        self._save()

    def _save(self) -> None:
        tmp = self.work / (self.FILE + ".tmp")
        tmp.write_text(json.dumps({"fingerprint": self.fp, "done": self._done}, indent=1) + "\n")
        os.replace(tmp, self.work / self.FILE)


def save_quality(path: Path, ck_at: dict, pmd_at: dict | None) -> None:
    enc = lambda m: None if m is None else [[p, c, v] for (p, c), v in sorted(m.items())]
    doc = {"ck": {u: enc(m) for u, m in ck_at.items()},
           "pmd": None if pmd_at is None else {u: enc(m) for u, m in pmd_at.items()}}
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(doc))
    os.replace(tmp, path)


def load_quality(path: Path) -> tuple[dict, dict | None]:
    dec = lambda l: None if l is None else {(p, c): v for p, c, v in l}
    doc = json.loads(path.read_text())
    return ({u: dec(m) for u, m in doc["ck"].items()},
            None if doc["pmd"] is None else {u: dec(m) for u, m in doc["pmd"].items()})


def measure(repo: Path, units: list[Unit], work: Path, out: Path, *, root: str, keep, full: bool,
            wiring_root: str | None = None, metrics_at: set[int] | None = None, ck_workers: int = 4) -> dict:
    """Every table of one chain or history, written to ``out``. ``metrics_at``: the units whose tree
    CK and PMD read (None: every unit). ``ck_workers``: CK runs at once (tools.ck_many).

    The long stages (the instrument, the places and shape passes, CK and PMD) are resumable: each
    leaves its output in ``work`` and is marked done (``Stages``), so a run that stops (out of memory,
    a crash, the machine) starts again after the last stage it finished, as long as nothing it read
    has changed. The tables are written afresh each time."""
    label = f"measure {out.parent.name}/{out.name}"
    stages = Stages(work, fingerprint(units, root, keep, full, wiring_root, metrics_at), label)
    live = sum(1 for u in units if not u.noop)
    if stages.done("instrument"):
        pull_path, breakups = work / "pull.jsonl", breakups_of(work / "refactorings.jsonl")
    else:
        with phase(label, f"the instrument and RefactoringMiner over {live} changes", items=live, kind="instrument"):
            pull_path, breakups = instrument_changes(repo, units, root, keep, work, wiring_root)
        stages.mark("instrument")
    # the estimate for the trees is of both passes: a run that resumes between them records no time
    both = not stages.done("places") and not stages.done("shape")
    with phase(label, f"the trees before {live} units (classes and shape)", items=live,
               kind="trees" if both else None):
        trees = Trees(repo, units, root, keep, work, full, wiring_root, stages)
    texts: dict[tuple[str, str], list[str]] = {}
    dirs = {u.tag: work / u.tag / ("prior" if full else "delta") for u in trees.units}

    def text_of(unit: str, path: str) -> list[str]:
        key = (unit, path)
        if key not in texts:
            f = dirs[unit] / path
            raw = f.read_bytes() if f.exists() else b""
            try:
                texts[key] = raw.decode("utf-8").splitlines()
            except UnicodeDecodeError:
                texts[key] = raw.decode("iso-8859-1").splitlines()
        return texts[key]

    # CK and PMD over every tree they read, in one batch (PMD in one JVM, CK ``ck_workers`` at a time)
    read_tags = [u.tag for u in trees.units if metrics_at is None or u.n in metrics_at]
    quality_path = work / "quality.json"
    if stages.done("ck and pmd"):
        ck_at, pmd_at = load_quality(quality_path)
    else:
        read_at = {u.tag: (dirs[u.tag] if full else _whole_tree(repo, u, root, keep, work))
                   for u in trees.units if u.tag in read_tags}
        with phase(label, f"CK and PMD over {len(read_at)} trees", items=len(read_at), kind="ck and pmd"):
            ck_at = tools.ck_many(read_at, workers=ck_workers)
            pmd_at = tools.pmd_many(read_at)
        save_quality(quality_path, ck_at, pmd_at)
        stages.mark("ck and pmd")
        if not full:
            for d in read_at.values():           # the whole trees are read once, and are large
                shutil.rmtree(d, ignore_errors=True)
    read_at = set(read_tags)
    ck_failed = sum(1 for t in read_tags if ck_at.get(t) is None)
    tables = Progress(label, total=len(trees.units), unit="units tabled", every=30)
    pull_in = _Groups(pull_path)
    intrusion = lines.Intrusions()
    placements: list[dict] = []
    n_records = problem_count = 0
    problem_examples: list[dict] = []
    open_rows: dict[str, dict] = {}
    members_spans: dict[str, list[tuple[int, int, int]]] = {}
    class_count = 0
    out.mkdir(parents=True, exist_ok=True)
    classes_file = (out / "classes.csv").open("w", newline="")
    classes_hash = hashlib.sha256()

    class _Hashed:
        def write(self, s: str) -> int:
            classes_hash.update(s.encode())
            return classes_file.write(s)

    classes = csv.DictWriter(_Hashed(), fieldnames=CLASS_FIELDS, lineterminator="\n", extrasaction="ignore")
    classes.writeheader()

    def close_class(row: dict) -> None:
        nonlocal class_count
        classes.writerow(row)
        members_spans.setdefault(row["cls"], []).append(
            (int(row["cp_from"]), int(row["cp_to"]),
             int(row.get("methods") or 0) + int(row.get("fields") or 0)))
        class_count += 1

    prev_n = None
    units_out = []
    for u, places, shapes in trees.walk():
        unit_records = pull_in.take(u.tag)
        n_records += len(unit_records)
        intruded_unit = intrusion.add(u.tag, unit_records)
        placements.extend(placement_rows(unit_records, {u.tag: places}, intruded_unit))
        for r in unit_records:
            if r["kind"] == "problem":
                problem_count += 1
                if len(problem_examples) < 20:
                    problem_examples.append(r)
        shaped = class_shape(shapes, text_of)
        coup = coupling(places)
        enc = encapsulation(places)
        decls = declarations(places)
        quality = {}
        if u.tag in read_at:
            ck = ck_at.get(u.tag) or {}
            pm = None if pmd_at is None else pmd_at.get(u.tag, {})
            for k, s in shaped.items():
                q = dict(ck.get((s["path"], simple(s["type"])), {}))
                if pm is not None:
                    q.update(pm.get((s["path"], simple(s["type"])), {"pmd_god_class": False, "pmd_data_class": False}))
                quality[k] = q
        for k, s in shaped.items():
            row = {"cls": k, "path": s["path"], "type": s["type"],
                   **{c: s[c] for c in ("methods", "size", "largest_share", "s1_long", "s2_stuck", "s3_junctions",
                                        "s4_outliers", "s4_max_z", "s5_gini", "cognitive")},
                   **coup.get(k, {"calls_out": 0, "calls_in": 0}),
                   **{c: enc.get(k, {}).get(c, 0) for c in ENCAPSULATION},
                   **{c: decls.get(k, {}).get(c, "") for c in DECLARATIONS},
                   **{c: quality.get(k, {}).get(c, "") for c in QUALITY}}
            row["link_weight"] = row["calls_out"] + row["calls_in"] + row["state_links"]
            values = tuple(row.values())
            o = open_rows.get(k)
            if o is not None and o["_values"] == values and o["cp_to"] == prev_n:
                o["cp_to"] = u.n
            else:
                if o is not None:
                    close_class(o)               # the class's values changed: its interval is closed
                o = {"cp_from": u.n, "cp_to": u.n, **row, "_values": values}
                open_rows[k] = o
        prev_n = u.n
        tables.step()
        texts.clear()                    # one unit's source is not needed after its shapes are read
    tables.done()
    pull_in.done()
    for o in open_rows.values():                 # classes still in the last tree (or gone since)
        close_class(o)
    classes_file.close()
    classes_sha256 = classes_hash.hexdigest()
    with phase(label, f"sinew over {len(placements)} placements", items=len(placements), kind="sinew"):
        sinew = sinew_rows(placements, members_lookup(members_spans))
    for u in units:
        units_out.append({"cp": u.n, "commit": u.commit, "parent": u.parent, "label": u.label, "noop": u.noop,
                          "date": u.date, **u.extra})
    write_csv(out / "placements.csv", placements, PLACEMENT_FIELDS)
    write_csv(out / "sinew.csv", sinew, SINEW_FIELDS)
    write_csv(out / "units.csv", units_out)
    write_csv(out / "breakups.csv", breakups, BREAKUP_FIELDS)
    (out / "instrument.json").write_text(json.dumps({
        "measure_version": MEASURE_VERSION,
        "records": n_records, "hosts": len(placements), "problems": problem_count,
        "problem_examples": problem_examples}, indent=1) + "\n")
    return {"units": len(units), "placements": len(placements), "class_rows": class_count,
            "classes_sha256": classes_sha256, "ck_failed": ck_failed, "resumed": stages.resumed}


ENCAPSULATION = ("fields", "state_fields", "private_members", "state_links")
DECLARATIONS = ("decl", "annotations", "supers", "method_decls")     # PLAN.md §11 row 31
QUALITY = ("ck_cbo", "ck_wmc", "ck_rfc", "ck_lcom_star", "ck_tcc", "ck_fanin", "ck_fanout",
           "pmd_god_class", "pmd_data_class")
PLACEMENT_FIELDS = ["cp", "cls", "path", "type", "signature", "host_new", "class_new", "injected", "pre_positions",
                    "added", "moved", "removed", "edits", "replacement", "placed", "intrudes", "new_lines_simple",
                    "new_lines", "choice_class", "forced", "held_by", "forced_necessity", "params_injected", "binding_method", "binding_class", "members",
                    "fields_visible", "bystanders", "foreign_members", "foreign_classes", "foreign",
                    "method_annotations", "param_annotations", "class_annotations", "class_supers", "class_decl"]
CLASS_FIELDS = ["cp_from", "cp_to", "cls", "path", "type", "methods", "size", "largest_share", "s1_long", "s2_stuck",
                "s3_junctions", "s4_outliers", "s4_max_z", "s5_gini", "cognitive", "calls_out", "calls_in",
                *ENCAPSULATION, "link_weight",
                *QUALITY, *DECLARATIONS]
SINEW_FIELDS = ["cp", "cls", "sinew", "gained", "changes", "placed_changes", "core_members", "cores", "veins", "kind",
                "core"]


def _whole_tree(repo: Path, u: Unit, root: str, keep, work: Path) -> Path:
    d = work / u.tag / "whole"
    if d.exists():
        shutil.rmtree(d)                         # half extracted by a run that stopped
    gitio.extract(repo, u.parent, root if root not in ("", ".") else "", d)
    for p in list(d.rglob("*")):
        if p.is_file() and not keep(str(p.relative_to(d))):
            p.unlink()
    return d


def sinew_rows(placements: list[dict], members_of=None) -> list[dict]:
    """Per class and unit that changed it: its sinew after the unit, read from the members each change
    bound (cores.py: core members against chance, cores split by avoidance), what the unit gained,
    and the units that changed it so far (changes: the change-frequency hotspot). Re-placements are
    not code placed; a unit that only edited or removed lines changes the class but binds nothing.
    ``members_of(cls, cp)``: the class's members (fields and methods) at the unit, for the chance
    level. Read lagged by the model (D6), so a placement is never explained by its own binding."""
    by_cp: dict[int, dict[str, set | None]] = {}
    for p in placements:
        if p["placed"] or p["edits"] or p["removed"]:
            cur = by_cp.setdefault(p["cp"], {})
            if p["placed"]:
                got = cur.get(p["cls"]) or set()
                got.update(p["members"].split())
                cur[p["cls"]] = got
            else:
                cur.setdefault(p["cls"], None)
    tracker = cores.Tracker()
    rows = []
    for cp in sorted(by_cp):
        for cls, bound in sorted(by_cp[cp].items()):
            rows.append(tracker.add(cp, cls, bound, members_of(cls, cp) if members_of else 0))
    return rows


def members_lookup(spans: dict[str, list[tuple[int, int, int]]]):
    """``members_of(cls, cp)`` from the class intervals written: methods and fields in the tree before
    the unit, or, for a class born at it, in the first tree after."""
    for v in spans.values():
        v.sort()

    def members_of(cls: str, cp: int) -> int:
        best = 0
        for a, b, n in spans.get(cls, []):
            if a <= cp <= b or a > cp:
                return n
            best = n
        return best
    return members_of


# ---------------------------------------------------------------- chains

def chain_dir(head: dict) -> Path:
    return OUT / head["dataset"] / f"{head['arm']}-{head.get('frontend') or ''}{'-' if head.get('frontend') else ''}chain{head['chain']}"


def measure_chain(reg: dict, ds: dict, head: dict, streamed: dict, force: bool = False) -> Path:
    out = chain_dir(head)
    meta = {"sha": head["sha"], "measure_version": MEASURE_VERSION}
    old = manifest.read(out)
    if not force and old and old.get("chain") == meta:
        return out
    repo = reg["repos"][head["repo"]]
    r = chains.roots(repo)
    cps = chains.checkpoints(repo["path"], head["sha"], repo["base_ref"])
    units = []
    for c in cps:
        s = streamed.get(c.cp, {})
        units.append(Unit(c.cp, c.commit, c.parent, c.rule, c.noop,
                          extra={"type": s.get("type", ""), "mutates": " ".join(map(str, s.get("mutates", []))),
                                 "problem": s.get("id", "")}))
    keep = lambda p: p.startswith(r["java_src"]) and tools.production(p)
    work = paths.WORK / "measure" / out.relative_to(OUT)
    if out.exists():
        shutil.rmtree(out)
    split = float(registry.model(reg)["forecast_split"])
    counts = measure(repo["path"], units, work, out, root=r["java_src"], keep=keep, full=True,
                     wiring_root=r["wiring_root"], metrics_at=metric_units(units, split, every=int(registry.model(reg).get("metrics_every", 5))))
    shutil.rmtree(work, ignore_errors=True)
    known = {"classes.csv": counts.pop("classes_sha256", "")}
    manifest.write(out, "measure chain", inputs={}, settings={"java_src": r["java_src"], "wiring_root": r["wiring_root"],
                                                             "forecast_split": split},
                   extra={"chain": meta, "head": head, "counts": counts}, known=known)
    return out


# ---------------------------------------------------------------- histories

def history_units(repo: Path, head: str = "HEAD", max_units: int | None = None, max_lines: int = 200,
                  agent_only: bool = False) -> list[Unit]:
    """A history's units, oldest first: every non-merge commit reachable from the pinned head that
    changes at most ``max_lines`` lines of production Java (placement-gravity-study's unit). With
    ``agent_only``, only commits declaring an agent (the sampler's signatures)."""
    sep, end = "\x1f", "\x1e"
    log = gitio.git(repo, "log", "--no-merges", "--date-order",
                    f"--format={end}%H{sep}%P{sep}%cI{sep}%aN <%aE>{sep}%cN <%cE>{sep}%B{sep}", "--numstat", head)
    found, said = [], []
    for record in log.split(end)[1:]:
        sha, parents, date, author, committer, message, stat = record.split(sep, 6)
        if len(parents.split()) != 1:
            continue
        n = 0
        for line in stat.splitlines():
            parts = line.split("\t")
            if len(parts) == 3 and parts[0].isdigit() and tools.production(tools.renamed_to(gitio.unquote(parts[2]))):
                n += int(parts[0]) + int(parts[1])
        if not 0 < n <= max_lines:
            continue
        found.append((sha, parents.split()[0], date, n))
        said.append((author, committer, message))
        if max_units and len(found) == max_units:
            break
    agents = declared_agents(said)
    units = []
    fixes = [bool(FIX.search(message)) for _, _, message in said]
    for (sha, parent, date, n), a, fix in zip(reversed(found), reversed(agents), reversed(fixes)):
        if agent_only and not a:
            continue
        units.append(Unit(len(units) + 1, sha, parent, sha[:12], date=date,
                          extra={"lines": n, "agents": " ".join(a), "fix": fix}))
    return units


SAMPLER = paths.LIB / "sampler" / "bin"
_DECLARE = ("import json, sys\nfrom open_source_repository_sampler import agents\n"
            "print(json.dumps([agents.declared(*c) for c in json.load(sys.stdin)]))")


def declared_agents(commits: list[tuple[str, str, str]]) -> list[list[str]]:
    if not commits:
        return []
    out = subprocess.run([str(SAMPLER / "python"), "-c", _DECLARE], input=json.dumps(commits),
                         check=True, capture_output=True, text=True).stdout
    return json.loads(out)


def metric_units(units: list[Unit], split: float, every: int | None = None, points: int = 20) -> set[int]:
    """The units whose tree CK and PMD read: a grid (every ``every`` units, or ``points`` along the
    history), the first unit after the forecast split, and the last. The model carries each class's
    value forward from the last tree read, so the metric models of the forecast (S2, H12) are fitted on
    values as they stood (to within the grid) and the forecast reads them where it starts (D8). S1 to S5
    come from the instrument at every unit."""
    live = [u.n for u in units if not u.noop]
    if not live:
        return set()
    step = every or max(1, len(live) // points)
    return set(live[::step]) | {live[min(len(live) - 1, int(len(live) * split))], live[-1]}


def measure_repo(clone: Path, out: Path, spec: dict, split: float) -> dict:
    """One cloned repository of a sample."""
    units = history_units(clone, max_units=spec.get("max_units"), agent_only=spec.get("commits") == "agent")
    if not units:
        out.mkdir(parents=True, exist_ok=True)
        (out / "empty").write_text("no units\n")
        return {"units": 0}
    at = metric_units(units, split)
    work = paths.WORK / "history" / out.name
    work.parent.mkdir(parents=True, exist_ok=True)
    pid = work.parent / f"{work.name}.pid"       # in use: make_room in another worker leaves it alone
    pid.write_text(f"{os.getpid()}\n")
    try:
        make_room(work)
        # A run that stops leaves ``work`` for the next to resume (Stages); a finished one clears it.
        counts = measure(clone, units, work, out, root=".", keep=tools.production, full=False, metrics_at=at,
                         ck_workers=1)
        shutil.rmtree(work, ignore_errors=True)
    finally:
        pid.unlink(missing_ok=True)
    return counts


def _in_use(d: Path) -> bool:
    """A folder another worker is measuring now (its pid file names a live process)."""
    try:
        os.kill(int((d.parent / f"{d.name}.pid").read_text().strip()), 0)
        return True
    except (OSError, ValueError):
        return False


ROOM_GB = 100       # free space wanted before a history starts: openjdk's folder passed 55 GB


def make_room(keep: Path, need_gb: float = ROOM_GB) -> None:
    """Clear the folders other stopped histories left for resuming, oldest first, until ``need_gb``
    is free (each starts afresh if it is read again). ``keep`` (the history about to be read) stays."""
    base = keep.parent
    if not base.exists():
        return
    free = lambda: shutil.disk_usage(base).free / 2**30
    others = sorted((d for d in base.iterdir() if d.is_dir() and d != keep and not _in_use(d)),
                    key=lambda d: d.stat().st_mtime)
    for d in others:
        if free() >= need_gb:
            break
        print(f"  {free():.0f} GB free: clearing {d.name}'s folder kept for resuming (it starts afresh if read again)",
              flush=True)
        shutil.rmtree(d, ignore_errors=True)
    if free() < need_gb:
        print(f"  only {free():.0f} GB free (wanted {need_gb:.0f} GB): a large history may fill the disk", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("chains")
    c.add_argument("--dataset", nargs="+", required=True)
    c.add_argument("--force", action="store_true")
    h = sub.add_parser("history")
    h.add_argument("--dataset", nargs="+", required=True)
    h.add_argument("--force", action="store_true")
    h.add_argument("--workers", type=int, default=2)
    r = sub.add_parser("repo")             # one clone, called by the sampler's `run`
    r.add_argument("--path", required=True)
    r.add_argument("--name", required=True)
    r.add_argument("--dataset", required=True)
    a = ap.parse_args()
    reg = registry.load()
    if a.cmd == "chains":
        heads = chains.read_heads()
        total = sum(1 for x in heads if x["dataset"] in a.dataset)
        prog = Progress("measure chains", total=total, unit="chains", every=0)
        for name in a.dataset:
            ds = registry.dataset(reg, name)
            mine = [x for x in heads if x["dataset"] == name]
            if not mine:
                raise SystemExit(f"{name}: no pinned heads; run step03 first")
            streamed = stream.load(reg, ds["stream"])
            for head in mine:
                d = measure_chain(reg, ds, head, streamed, a.force)
                prog.step(note=f"{name}/{d.name}")
        prog.done()
    elif a.cmd == "repo":
        ds = registry.dataset(reg, a.dataset)
        spec = registry.sample(reg, ds["sample"])
        out = OUT / a.dataset / a.name.replace("/", "__")
        old = manifest.read(out)
        if old is None or (old.get("settings") or {}).get("measure_version") != MEASURE_VERSION:
            counts = measure_repo(Path(a.path), out, spec, float(registry.model(reg)["forecast_split"]))
            known = {"classes.csv": counts.pop("classes_sha256", "")}
            manifest.write(out, "measure history repository", settings={"measure_version": MEASURE_VERSION},
                           extra={"repository": a.name, "counts": counts, "head": gitio.head(Path(a.path))},
                           known=known)
    else:
        from . import histories
        for name in a.dataset:
            histories.measure_dataset(reg, name, a.force, a.workers, version=MEASURE_VERSION)


if __name__ == "__main__":
    main()
