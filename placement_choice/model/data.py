"""From the measured tables to the model's data (PLAN.md §3, §4).

A **class choice** is one class receiving new lines in one unit (D4). Its candidates are the classes
in the tree before the unit. It is a **birth** when the class was not among them. For each candidate
the forces are read as they stood before the unit. One core model reads the same on any code (agent
chains and open-source histories alike; handlers are not read, §11 row 7):

- mass: earlier class choices into the class, in this chain or history
- size: positions of its methods' bodies (D1: a symptom; in the choice model for H2's reading, out of
  paper B's forces)
- home: by line, not by label: the unit edits existing lines of the class (edits or removals,
  re-placements set apart); its count of edited hosts
- sinew: re-use beyond chance over the class's core members (cores.py), read ``lag`` units before
  (D6), so it is never the placement's own binding

Beside the core, where the agent runs give them: ``home_label`` (for a problem labelled mutative, the
earlier placements of the problems it mutates into the class) and ``relevance`` (the class is named or
implied by the problem's spec, D5). And the competitors: ``changes`` (earlier units that changed it,
the change-frequency hotspot), shape S1 to S5 and the quality metrics (H9, S2, S3).

Beside the core, apart from it (PLAN.md §11 row 31; ``convention``): each candidate's **role** (its
kind of declaration, own annotations and supertypes, rare roles pooled), its **kin** (how many of its
methods are of the unit's kinds of new code) and whether a chosen class had a **rival** of its role in
the tree. They are kept on the choice beside ``feats``, never in them, so the core model and every
reading built on ``feats`` are unchanged by them.

A unit is **mutative** by line: it edits existing lines of a class that was in the tree before it (the
same on any code). The stream's label is kept as ``labelled`` for H5's labelled reading. A choice is
**forced** when any of its new-line placements had no other class to go to.
"""

from __future__ import annotations

import csv
import heapq
import json
import math
from array import array
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from .. import paths

CORE = ["mass", "size", "home", "sinew"]
EXTRA = ["home_label", "relevance"]
FORCES = CORE
INDICATORS = {"relevance", "pmd_god_class", "pmd_data_class"}
PLAIN = {"s5_gini", "largest_share", "s4_max_z", "ck_lcom_star", "ck_tcc"}
SHAPE = ["s1_long", "s2_stuck", "s3_junctions", "s4_outliers", "s5_gini"]
QUALITY = ["ck_cbo", "ck_wmc", "ck_rfc", "ck_lcom_star", "ck_tcc", "pmd_god_class", "calls_in", "calls_out"]
HOTSPOT = ["changes"]
CARRIED = ["ck_cbo", "ck_wmc", "ck_rfc", "ck_lcom_star", "ck_tcc", "ck_fanin", "ck_fanout", "pmd_god_class",
           "pmd_data_class"]
NUMERIC = ["size", "methods", "largest_share", "s1_long", "s2_stuck", "s3_junctions", "s4_outliers", "s4_max_z",
           "s5_gini", "cognitive", "calls_out", "calls_in", "ck_cbo", "ck_wmc", "ck_rfc", "ck_lcom_star", "ck_tcc",
           "ck_fanin", "ck_fanout", "fields", "state_fields", "private_members", "state_links", "link_weight"]


def transform(name: str, v: np.ndarray) -> np.ndarray:
    """Counts on log(1 + x); indicators and ratios as they are."""
    v = np.asarray(v, float)
    if name in INDICATORS or name in PLAIN:
        return v
    return np.log1p(np.clip(v, 0, None))


@dataclass
class Choice:
    cluster: str
    arm: str
    cp: int
    stage: float              # cp / last unit
    mutative: bool            # by line: the unit edits existing lines
    problem: str
    cls: str
    born: bool
    forced: bool
    dsinew: int               # sinew the class gained at this unit
    lines: int                # positions of new lines placed in the class at this unit
    labelled: bool = False    # the stream labels the problem mutative (agent runs only)
    forced_necessity: bool = False   # no other class could have held the code (injection read as choice)
    handed: bool = False      # the code used a parameter the framework fills (free: no member of the class)
    cand: list[str] = field(default_factory=list)
    feats: dict[str, np.ndarray] = field(default_factory=dict)
    # PLAN.md §11 row 31, filled only when load_cluster is given ``convention`` settings
    roles: list[str] = field(default_factory=list)       # per candidate, its role (pooled)
    kin: np.ndarray | None = None                        # per candidate, its methods of the unit's kinds
    kin_beside: np.ndarray | None = None                 # the same under the other kind (kind_params flipped)
    kinds: frozenset = frozenset()                       # the kinds of this choice's new code
    rival: bool = False                                  # another class of the chosen class's role was in the tree
    read: np.ndarray | None = None                       # per candidate, its file read before the first edit (c);
                                                         # None: no session parsed for the unit

    @property
    def late(self) -> bool:
        return self.stage > 0.5

    @property
    def chosen_index(self) -> int:
        return self.cand.index(self.cls) if not self.born else -1


@dataclass
class Cluster:
    """One chain or history, with what the readings, the simulation and the horizon need."""
    name: str
    arm: str
    last: int
    choices: list[Choice]
    sinew_end: dict[str, int]                 # every class that changed: its sinew at the end
    sinew_at: dict[str, list[tuple[int, int]]]  # class -> [(unit, sinew after it)]
    start: dict[str, dict]                    # classes before the first unit with a choice: size
    added: dict[int, int]                     # unit -> positions of new lines placed
    units: dict[int, dict]
    split_cp: int | None = None               # the first unit of the held-out part (D8)
    series: dict | None = None                # class -> [(unit, fields, link_weight)], H10
    snapshot: dict | None = None              # every class at split_cp, features as they stood
    edits_at: dict = field(default_factory=dict)    # unit -> {class: edited hosts} (home by line)
    size_end: dict = field(default_factory=dict)    # class -> size in the last tree read
    kind_end: dict = field(default_factory=dict)    # class -> gas, single, several or early at the end
    births: dict = field(default_factory=dict)      # class -> {cp, size, logic} for classes born here
    methods: list = field(default_factory=list)     # (class#method, new method) per new-lines placement
    # the outside measures of a black hole and the literature's flag (PLAN.md §11 row 12)
    touched: dict = field(default_factory=dict)     # unit -> the classes its change placed, edited or removed code in
    breakups: dict | None = None                    # class -> units that took code out of it (None: not read)
    god_end: dict = field(default_factory=dict)     # class -> PMD GodClass at its last reading
    stratum: str = ""                               # the stack within its arm (the front end), where runs.yaml gives one
    uses: dict = field(default_factory=dict)        # class -> the member sets its changes bound, in order (row 16)
    members: dict = field(default_factory=dict)     # class -> its members (methods and fields) at its last reading
    # PLAN.md §11 row 31 (``convention``): whether the tables carry the raw declarations (MEASURE_VERSION 9),
    # the new-lines placements counted by kind, and each class born into a role that already had a class
    # with code of the same kind (reading b)
    declared: bool = False
    kind_counts: dict = field(default_factory=dict)
    seconds: list = field(default_factory=list)
    sessions: dict = field(default_factory=dict)    # unit -> its agent session was found and parsed (reading c)
    globs: dict = field(default_factory=dict)       # the sessions' globs: expanded, unmatched, unresolvable

    def training(self) -> "Cluster":
        """The cluster up to the split: its choices before split_cp."""
        return Cluster(self.name, self.arm, self.last, [c for c in self.choices if c.cp < (self.split_cp or 10**9)],
                       self.sinew_end, self.sinew_at, self.start, self.added, self.units, series=self.series,
                       edits_at=self.edits_at, size_end=self.size_end, kind_end=self.kind_end, births=self.births,
                       methods=self.methods, touched=self.touched, breakups=self.breakups, god_end=self.god_end,
                       uses=self.uses, members=self.members)

    def evolving(self, before: int | None = None) -> set[str]:
        """Classes that received new lines in at least two units (a change of one is not change),
        counting the units before ``before`` only, if given."""
        n: dict[str, int] = {}
        for ch in self.choices:
            if before is None or ch.cp < before:
                n[ch.cls] = n.get(ch.cls, 0) + 1
        return {k for k, v in n.items() if v >= 2}


def _bool(x) -> bool:
    return str(x) == "True"


def _num(x) -> float:
    try:
        v = float(x)
        return v if math.isfinite(v) else 0.0
    except (TypeError, ValueError):
        return 0.0


def _read(path: Path) -> list[dict]:
    if not path.exists() or path.stat().st_size == 0:
        return []
    with path.open() as f:
        return list(csv.DictReader(f))


#: The class table's numeric columns. path and type are not read: the model keys a class by ``cls``
#: and no feature uses the file path or type.
_ROW_FIELDS = ["size", "methods", "largest_share", "s1_long", "s2_stuck", "s3_junctions", "s4_outliers",
               "s4_max_z", "s5_gini", "cognitive", "calls_out", "calls_in", "fields", "state_fields",
               "private_members", "state_links", "link_weight", "ck_cbo", "ck_wmc", "ck_rfc",
               "ck_lcom_star", "ck_tcc", "ck_fanin", "ck_fanout"]
_PMD = ("", "True", "False")
#: The raw declarations of a class (PLAN.md §11 row 31; measure.DECLARATIONS), read only when present
_DECL_FIELDS = ("decl", "annotations", "supers", "method_decls")


class _ClassTable:
    """The class intervals, column by column. A long history's classes.csv is hundreds of megabytes and
    millions of rows; as a list of dictionaries it is several gigabytes. The row is read by a small
    view (``_Row.get``) only while the class is in the tree."""

    def __init__(self, path: Path):
        self.cp_from = array("i")
        self.cp_to = array("i")
        self.cols = {f: array("d") for f in _ROW_FIELDS}
        self.pmd_god = bytearray()
        self.pmd_data = bytearray()
        self.row_cls: list[str] = []
        self.by_cls: dict[str, list[int]] = {}
        self.order: list[int] = []
        # the raw declarations (row 31): per row an index into the distinct tuples, as a long history
        # repeats a class's declarations over many intervals
        self.decl_idx = array("i")
        self.decl_vals: list[tuple[str, ...]] = []
        self.declared = False
        # each row's file (reading c: a class is read when its file is), interned
        self.path_idx = array("i")
        self.path_vals: list[str] = []
        if not path.exists() or path.stat().st_size == 0:
            return
        index: dict[str, str] = {}
        decl_at: dict[tuple, int] = {}
        with path.open(newline="") as f:
            reader = csv.reader(f)
            header = next(reader)
            at = {name: i for i, name in enumerate(header)}
            cls_i, from_i, to_i = at["cls"], at["cp_from"], at["cp_to"]
            god_i, data_i = at["pmd_god_class"], at["pmd_data_class"]
            self.declared = all(f in at for f in _DECL_FIELDS)
            decl_i = [at[f] for f in _DECL_FIELDS] if self.declared else []
            path_i = at.get("path")
            path_at: dict[str, int] = {}
            for row in reader:
                cls = index.setdefault(row[cls_i], row[cls_i])
                i = len(self.cp_from)
                self.cp_from.append(int(row[from_i]))
                self.cp_to.append(int(row[to_i]))
                self.row_cls.append(cls)
                self.by_cls.setdefault(cls, []).append(i)
                for name, col in self.cols.items():
                    v = row[at[name]]
                    col.append(float(v) if v else math.nan)
                g, d = row[god_i], row[data_i]
                self.pmd_god.append(1 if g == "True" else 2 if g == "False" else 0)
                self.pmd_data.append(1 if d == "True" else 2 if d == "False" else 0)
                if decl_i:
                    t = tuple(row[j] for j in decl_i)
                    self.decl_idx.append(decl_at.setdefault(t, len(decl_at)))
                if path_i is not None:
                    self.path_idx.append(path_at.setdefault(row[path_i], len(path_at)))
        self.decl_vals = [t for t, _ in sorted(decl_at.items(), key=lambda kv: kv[1])]
        self.path_vals = [t for t, _ in sorted(path_at.items(), key=lambda kv: kv[1])] if path_i is not None else []
        self.order = sorted(range(len(self.cp_from)), key=self.cp_from.__getitem__)
        for v in self.by_cls.values():
            v.sort(key=self.cp_from.__getitem__)
        self._carry_quality()

    def _carry_quality(self) -> None:
        """CK and PMD are read on a grid: each class carries its last reading forward (the old
        ``last_q``)."""
        for idxs in self.by_cls.values():
            last = None
            for i in idxs:
                if not math.isnan(self.cols["ck_wmc"][i]) or self.pmd_god[i]:
                    last = {f: (self.pmd_god[i] if f == "pmd_god_class" else
                                self.pmd_data[i] if f == "pmd_data_class" else self.cols[f][i])
                            for f in CARRIED}
                elif last is not None:
                    for f in CARRIED:
                        if f == "pmd_god_class":
                            self.pmd_god[i] = last[f]
                        elif f == "pmd_data_class":
                            self.pmd_data[i] = last[f]
                        else:
                            self.cols[f][i] = last[f]


class _Row:
    __slots__ = ("t", "i")

    def __init__(self, table: _ClassTable, i: int):
        self.t, self.i = table, i

    def get(self, k: str, default=None):
        if k == "pmd_god_class":
            return _PMD[self.t.pmd_god[self.i]]
        if k == "pmd_data_class":
            return _PMD[self.t.pmd_data[self.i]]
        col = self.t.cols.get(k)
        return default if col is None else col[self.i]


# ---- convention: role, kind and kin (PLAN.md §11 row 31) ----

#: Annotations that mark no role or kind, dropped before role and kind are formed (the instrument
#: records every annotation as declared). runs.yaml ``model: convention_ignore`` overrides it.
CONVENTION_IGNORE = ("Override", "Deprecated", "SuppressWarnings", "SafeVarargs", "FunctionalInterface",
                     "Nullable", "NonNull", "NotNull", "Nonnull", "CheckForNull")


@dataclass(frozen=True)
class Convention:
    """How role and kind are formed from the raw declarations (row 31): the annotations dropped first,
    the classes of a chain or history a role needs not to be pooled into ``other``, and whether the
    kind of new code reads its method's parameters' annotations too (on: the row's definition, as
    amended; off: the method's own annotations alone, the reading beside it)."""
    ignore: frozenset = frozenset(CONVENTION_IGNORE)
    min_role_classes: int = 5
    kind_params: bool = True


def convention_of(settings: dict) -> Convention:
    ig = settings.get("convention_ignore")
    return Convention(frozenset(CONVENTION_IGNORE if ig is None else ig),
                      int(settings.get("convention_min_role_classes", 5)),
                      bool(settings.get("convention_kind_params", True)))


def role_of(decl: str, annotations: str, supers: str, conv: Convention) -> str:
    """A class's role (row 31): its kind of declaration, its own annotations (those marking no role
    dropped) and the types it extends or implements. A plain class declaring neither is ``none``; an
    interface, enum, record or abstract class declaring neither is its kind of declaration alone."""
    a = sorted(set(str(annotations or "").split()) - conv.ignore)
    sp = sorted(set(str(supers or "").split()))
    d = decl or "class"
    if not a and not sp:
        return "none" if d == "class" else d
    return f"{d}@{'+'.join(a)}:{'+'.join(sp)}"


def kind_of(annotations, param_annotations, conv: Convention) -> str:
    """The kind of new code (row 31, as amended): the annotations of the method that receives it and of
    its parameters (after ``|``), ``plain`` if there are none; without ``kind_params``, the method's
    own annotations alone (the reading beside it)."""
    a = sorted(set(annotations or ()) - conv.ignore)
    pa = sorted(set(param_annotations or ()) - conv.ignore) if conv.kind_params else []
    if not a and not pa:
        return "plain"
    return "+".join(a) + ("|" + "+".join(pa) if conv.kind_params else "")


def method_kinds(method_decls: str, conv: Convention) -> dict[str, int]:
    """A class's methods counted by kind, from measure.declarations' ``token=count;...``."""
    out: dict[str, int] = {}
    for tok in filter(None, str(method_decls or "").split(";")):
        t, n = tok.rsplit("=", 1)
        a, _, pa = t.partition("|")
        k = kind_of(a.split("+") if a else [], pa.split("+") if pa else [], conv)
        out[k] = out.get(k, 0) + int(n)
    return out


def simple(key: str) -> str:
    return key.rsplit("/", 1)[-1].split(".")[-1]


def edited(p: dict) -> bool:
    """The placement edits or removes existing lines (a re-placement is code moved, not an edit)."""
    return (_num(p.get("edits")) > 0 or _num(p.get("removed")) > 0) and not _bool(p.get("replacement"))


def load_relevance(stream: str | None) -> dict[str, set[str]]:
    """problem id -> the class names judged relevant to it (D5); empty where not judged."""
    if not stream:
        return {}
    f = paths.RESULTS / "relevance" / stream / "relevance.json"
    if not f.exists():
        return {}
    return {k: set(v) for k, v in json.loads(f.read_text()).items()}


def load_cluster(d: Path, arm: str, *, lag: int = 1, rule: str = "new_lines", relevance=None,
                 alt_sample: int | None = None, rng: np.random.Generator | None = None,
                 split: float | None = None, convention: Convention | None = None) -> Cluster | None:
    units = {int(u["cp"]): u for u in _read(d / "units.csv")}
    if not units:
        return None
    placements = _read(d / "placements.csv")
    ct = _ClassTable(d / "classes.csv")
    sinew_rows = _read(d / "sinew.csv")
    last = max(units)
    relevance = relevance or {}
    rows_of = ct.by_cls
    size_end = {k: _num(ct.cols["size"][v[-1]]) for k, v in rows_of.items()}
    # sinew after each unit that changed a class, and changes
    sinew_at: dict[str, list[tuple[int, int]]] = {}
    changes_at: dict[str, list[tuple[int, int]]] = {}
    gained: dict[tuple[int, str], int] = {}
    kind_end: dict[str, str] = {}
    for r in sinew_rows:
        sinew_at.setdefault(r["cls"], []).append((int(r["cp"]), int(r["sinew"])))
        changes_at.setdefault(r["cls"], []).append((int(r["cp"]), int(r["changes"])))
        gained[(int(r["cp"]), r["cls"])] = int(r["gained"])
        kind_end[r["cls"]] = r.get("kind") or ""
    for v in list(sinew_at.values()) + list(changes_at.values()):
        v.sort()
    # role and kin (PLAN.md §11 row 31): only with ``convention`` and tables that carry the declarations
    conv = convention if convention is not None and ct.declared else None
    if conv is not None:
        raw_role = [role_of(t[0], t[1], t[2], conv) for t in ct.decl_vals]
        held_kinds = [method_kinds(t[3], conv) for t in ct.decl_vals]
        # the reading beside it (row 31): the kind with kind_params flipped, for kin alone
        conv_b = Convention(conv.ignore, conv.min_role_classes, not conv.kind_params)
        held_b = [method_kinds(t[3], conv_b) for t in ct.decl_vals]
        holders: dict[str, int] = {}
        for idxs in rows_of.values():
            for r in {raw_role[ct.decl_idx[i]] for i in idxs}:
                holders[r] = holders.get(r, 0) + 1
        pooled = [r if holders.get(r, 0) >= conv.min_role_classes else "other" for r in raw_role]
        role_at = lambda i: pooled[ct.decl_idx[i]]
        kinds_at = lambda i: held_kinds[ct.decl_idx[i]]
    kind_counts: dict[str, int] = {}
    seconds: list[dict] = []
    # reading c: the files each unit's agent session printed before its first edit (sessions.py)
    parsed: dict[int, bool] = {}
    reads_at: dict[int, set[str]] = {}
    globs: dict[str, int] = {}
    sd = d / "sessions"
    if conv is not None and (sd / "sessions.json").exists() and ct.path_vals:
        per = json.loads((sd / "sessions.json").read_text())
        parsed = {int(k): bool(v.get("parsed")) for k, v in per.items()}
        for g in ("globs_expanded", "globs_unmatched", "globs_unresolvable"):
            globs[g] = sum(int(v.get(g, 0)) for v in per.values())
        for r in _read(sd / "reads.csv"):
            reads_at.setdefault(int(r["cp"]), set()).add(r["path"])
    seen_in_tree: set[str] = set()
    first_tree = True

    def as_of(series: dict[str, list[tuple[int, int]]], cls: str, cp: int) -> int:
        v = 0
        for c, s in series.get(cls, []):
            if c <= cp:
                v = s
            else:
                break
        return v

    by_cp: dict[int, list[dict]] = {}
    for p in placements:
        by_cp.setdefault(int(p["cp"]), []).append(p)
    live = sorted(cp for cp, rows in by_cp.items() if any(_bool(p[rule]) for p in rows))
    split_cp = live[min(len(live) - 1, int(len(live) * split))] if (split and live) else None
    snapshot = None
    mass: dict[str, int] = {}
    placed_by: dict[int, dict[str, int]] = {}
    choices: list[Choice] = []
    added: dict[int, int] = {}
    edits_at: dict[int, dict[str, int]] = {}
    births: dict[str, dict] = {}
    methods: list[tuple[str, bool]] = []
    start_cp = live[0] if live else min(units)
    start_sizes = None
    order = ct.order
    at = 0
    active: dict[str, _Row] = {}
    ends: list[tuple[int, str, int]] = []
    for cp in sorted(by_cp):
        while at < len(order) and ct.cp_from[order[at]] <= cp:
            i = order[at]
            cls = ct.row_cls[i]
            active[cls] = _Row(ct, i)
            heapq.heappush(ends, (ct.cp_to[i], cls, i))
            at += 1
        while ends and ends[0][0] < cp:
            _, cls, i = heapq.heappop(ends)
            r = active.get(cls)
            if r is not None and r.i == i:
                del active[cls]
        cands = active
        if conv is not None:
            by_role: dict[str, list[str]] = {}
            for n, r in active.items():
                by_role.setdefault(role_at(r.i), []).append(n)
            # reading b: a class first in the tree here, born into a role that already had a class with
            # code of the same kind (the classes of the first tree read are not births)
            for n in sorted(set(active) - seen_in_tree):
                if first_tree:
                    break
                ro = role_at(active[n].i)
                mine = {k for k, v in kinds_at(active[n].i).items() if v > 0}
                if ro == "other" or not mine:
                    continue
                older = [o for o in sorted(by_role.get(ro, [])) if o in seen_in_tree
                         and mine & {k for k, v in kinds_at(active[o].i).items() if v > 0}]
                if older:
                    shared = mine & {k for o in older for k, v in kinds_at(active[o].i).items() if v > 0}
                    seconds.append({"cls": n, "cp": cp, "role": ro, "kinds": sorted(shared), "older": older})
            seen_in_tree.update(active)
            first_tree = False
        if cp == start_cp:
            start_sizes = {n: _num(r.get("size")) for n, r in active.items()}
        rows = by_cp[cp]
        u = units.get(cp, {})
        labelled = u.get("type") == "mutative"
        mutates = [int(m) for m in str(u.get("mutates") or "").split()]
        problem = u.get("problem") or u.get("label") or ""
        home_label: dict[str, int] = {}
        for m in mutates:
            for c, k in placed_by.get(m, {}).items():
                home_label[c] = home_label.get(c, 0) + k
        home: dict[str, int] = {}
        for p in rows:
            if edited(p) and p["cls"] in cands:
                home[p["cls"]] = home.get(p["cls"], 0) + 1
        edits_at[cp] = home
        mutative = bool(home)
        chosen: dict[str, dict] = {}
        for p in rows:
            if _bool(p[rule]):
                c = chosen.setdefault(p["cls"], {"forced": False, "necessity": False, "handed": False, "lines": 0,
                                                 "kinds": set(), "kinds_b": set()})
                if conv is not None:
                    ma, pa = str(p.get("method_annotations") or "").split(), str(p.get("param_annotations") or "").split()
                    k = kind_of(ma, pa, conv)
                    c["kinds"].add(k)
                    c["kinds_b"].add(kind_of(ma, pa, conv_b))
                    kind_counts[k] = kind_counts.get(k, 0) + 1
                c["forced"] = c["forced"] or _bool(p["forced"])
                c["necessity"] = c["necessity"] or _bool(p.get("forced_necessity"))
                c["handed"] = c["handed"] or _num(p.get("params_injected")) > 0
                c["lines"] += int(_num(p["added"]) - _num(p["moved"]))
                methods.append((f"{p['cls']}#{p.get('signature', '')}", _bool(p.get("host_new"))))
        added[cp] = sum(c["lines"] for c in chosen.values())
        names = sorted(cands)
        rel = relevance.get(problem, set())
        base = {
            "mass": np.array([mass.get(n, 0) for n in names], float),
            "size": np.array([_num(cands[n].get("size")) for n in names]),
            "home": np.array([home.get(n, 0) for n in names], float),
            "sinew": np.array([as_of(sinew_at, n, cp - lag) for n in names], float),
            "home_label": np.array([home_label.get(n, 0) if labelled else 0 for n in names], float),
            "relevance": np.array([simple(n) in rel for n in names], float),
            "changes": np.array([as_of(changes_at, n, cp - 1) for n in names], float),
        }
        for k in NUMERIC:
            if k != "size":
                base[k] = np.array([_num(cands[n].get(k)) for n in names])
        base["pmd_god_class"] = np.array([_bool(cands[n].get("pmd_god_class")) for n in names], float)
        if cp == split_cp:
            snapshot = {"cp": cp, "cand": names, "feats": base, "mutative": mutative}
        # A class receives new lines at most once a unit, so a unit's choices into existing classes are
        # one set drawn without repeats; its likelihood sums over the orders it could have been drawn in
        # (fitting.clogit). Every choice of the unit carries the same candidates.
        if conv is not None:
            unit_kinds = {k for c in chosen.values() for k in c["kinds"]}
            roles_all = [role_at(cands[n].i) for n in names]
            kin_all = np.array([sum(kinds_at(cands[n].i).get(k, 0) for k in unit_kinds) for n in names], float)
            unit_b = {k for c in chosen.values() for k in c["kinds_b"]}
            kin_b = np.array([sum(held_b[ct.decl_idx[cands[n].i]].get(k, 0) for k in unit_b) for n in names], float)
            role_n: dict[str, int] = {}
            for r in roles_all:
                role_n[r] = role_n.get(r, 0) + 1
            pos = {n: i for i, n in enumerate(names)}
            got = reads_at.get(cp, set())
            read_all = (np.array([ct.path_vals[ct.path_idx[cands[n].i]] in got for n in names], float)
                        if parsed.get(cp) else None)
        idx = list(range(len(names)))
        if alt_sample and len(names) > alt_sample + len(chosen) and rng is not None:
            others = [i for i in idx if names[i] not in chosen]
            pick = set(rng.choice(others, alt_sample, replace=False).tolist())
            idx = [i for i in idx if i in pick or names[i] in chosen]
        for c, info in sorted(chosen.items()):
            born = c not in cands
            if born and c not in births:
                after = next((i for i in rows_of.get(c, []) if ct.cp_from[i] > cp), None)
                births[c] = {"cp": cp,
                             "size": _num(ct.cols["size"][after]) if after is not None else float(info["lines"]),
                             "logic": after is not None and (_num(ct.cols["cognitive"][after]) > 0
                                                              or _num(ct.cols["calls_out"][after]) > 0)}
            choices.append(Choice(
                cluster=str(d), arm=arm, cp=cp, stage=cp / last, mutative=mutative, problem=problem, cls=c,
                born=born, forced=info["forced"], dsinew=gained.get((cp, c), 0), lines=info["lines"],
                labelled=labelled, forced_necessity=info["necessity"], handed=info["handed"],
                cand=[names[i] for i in idx],
                feats={k: v[idx].astype(np.float32) for k, v in base.items()}))
            if conv is not None:
                ch = choices[-1]
                ch.roles = [roles_all[i] for i in idx]
                ch.kin = kin_all[idx].astype(np.float32)
                ch.kin_beside = kin_b[idx].astype(np.float32)
                ch.kinds = frozenset(info["kinds"])
                ch.rival = not born and role_n.get(roles_all[pos[c]], 0) >= 2
                ch.read = None if read_all is None else read_all[idx].astype(np.float32)
        for c in chosen:
            mass[c] = mass.get(c, 0) + 1
        pb = placed_by.setdefault(cp, {})
        for p in rows:
            if _bool(p["placed"]):
                pb[p["cls"]] = pb.get(p["cls"], 0) + 1
    if start_sizes is None:
        start_sizes = {}
        for i in order:
            if ct.cp_from[i] > start_cp:
                break
            if ct.cp_to[i] >= start_cp:
                start_sizes[ct.row_cls[i]] = _num(ct.cols["size"][i])
    start = {n: {"size": s} for n, s in start_sizes.items()}
    sinew_end = {c: s[-1][1] for c, s in sinew_at.items()}
    series: dict[str, list[tuple[int, float, float]]] = {
        cls: [(ct.cp_from[i], _num(ct.cols["fields"][i]), _num(ct.cols["link_weight"][i])) for i in idxs]
        for cls, idxs in rows_of.items()}
    touched = {cp: {p["cls"] for p in rows} for cp, rows in by_cp.items()}
    breakups = None
    if (d / "breakups.csv").exists():
        breakups = {}
        for r in _read(d / "breakups.csv"):
            breakups.setdefault(r["cls"], []).append(int(r["cp"]))
    bound: dict[tuple[int, str], set] = {}
    for p in placements:
        if _bool(p["placed"]):
            bound.setdefault((int(p["cp"]), p["cls"]), set()).update(str(p.get("members") or "").split())
    uses: dict[str, list[set]] = {}
    for (cp, k), got in sorted(bound.items()):
        uses.setdefault(k, []).append(got)
    members = {k: int(_num(ct.cols["methods"][v[-1]]) + _num(ct.cols["fields"][v[-1]]))
               for k, v in rows_of.items()}
    god_end = {k: _PMD[ct.pmd_god[v[-1]]] == "True" for k, v in rows_of.items()
               if _PMD[ct.pmd_god[v[-1]]] in ("True", "False")}
    return Cluster(str(d), arm, last, choices, sinew_end, sinew_at, start, added, units, split_cp=split_cp,
                   snapshot=snapshot, series=series, edits_at=edits_at, size_end=size_end, kind_end=kind_end,
                   births=births, methods=methods, touched=touched, breakups=breakups, god_end=god_end,
                   uses=uses, members=members, declared=conv is not None, kind_counts=kind_counts, seconds=seconds,
                   sessions=parsed, globs=globs)


def load_dataset(ds: dict, settings: dict, relevance: dict | None = None, seed: int = 0) -> dict[str, list[Cluster]]:
    """Every chain (or repository) of a data set, by arm. A history's arm is the data set itself."""
    root = paths.RESULTS / "measure" / ds["name"]
    rng = np.random.default_rng(seed)
    out: dict[str, list[Cluster]] = {}
    history = ds["kind"] == "history"
    for d in sorted(p for p in root.iterdir() if p.is_dir() and (p / "units.csv").exists()) if root.exists() else []:
        arm = "history" if history else d.name.split("-")[0]
        c = load_cluster(d, arm, lag=int(settings.get("sinew_lag", 1)), rule=settings.get("new_lines_rule", "new_lines"),
                         relevance=relevance, alt_sample=settings.get("alt_sample") if history else None, rng=rng,
                         split=float(settings.get("forecast_split", 0.6)), convention=convention_of(settings))
        if c is not None and c.choices:
            # a chain's directory is <arm>-chain<n>, or <arm>-<front end>-chain<n> where the data set
            # crosses the forms with front ends (measure.chain_dir)
            bits = d.name.split("-")
            c.stratum = bits[1] if not history and len(bits) >= 3 else ""
            out.setdefault(arm, []).append(c)
    return out


def arms_of(ds: dict) -> list[str]:
    """The arms in the order runs.yaml lists them: the first is set against the second."""
    if ds["kind"] == "history":
        return ["history"]
    seen = []
    for s in ds["sources"]:
        if s["arm"] not in seen:
            seen.append(s["arm"])
    return seen


# ---- design matrices ----

def choice_matrix(clusters: list[Cluster], features: list[str], where=None):
    """The conditional logit's long data: one group per (chain, unit), over the classes in the tree
    before it, with every class the unit chose marked (a set of one or more). Births are not in it.
    ``where(choice)`` selects choices (default: every non-birth). Returns X, group, chosen, cluster."""
    Xs, groups, chosen, cl = [], [], [], []
    g = 0
    for c in clusters:
        by_cp: dict[int, list[Choice]] = {}
        for ch in c.choices:
            if not ch.born and (where is None or where(ch)):
                by_cp.setdefault(ch.cp, []).append(ch)
        for cp, chs in sorted(by_cp.items()):
            first = chs[0]
            k = len(first.cand)
            if k < 2 or len(chs) >= k:
                continue
            Xs.append(np.column_stack([transform(f, first.feats[f]) for f in features]) if features else np.zeros((k, 0)))
            groups.append(np.full(k, g))
            y = np.zeros(k, bool)
            for ch in chs:
                y[ch.chosen_index] = True
            chosen.append(y)
            cl.append(np.full(k, c.name, dtype=object))
            g += 1
    if not Xs:
        return np.zeros((0, len(features))), np.zeros(0, int), np.zeros(0, bool), np.zeros(0, object)
    return np.vstack(Xs), np.concatenate(groups), np.concatenate(chosen), np.concatenate(cl)


def usable(X: np.ndarray, group: np.ndarray, features: list[str]) -> list[int]:
    """Features that vary within at least one choice (a constant within every choice has no weight)."""
    keep = []
    for j in range(X.shape[1]):
        col = X[:, j]
        starts = np.r_[0, np.flatnonzero(np.diff(group)) + 1]
        lo = np.minimum.reduceat(col, starts)
        hi = np.maximum.reduceat(col, starts)
        if np.any(hi - lo > 1e-12):
            keep.append(j)
    return keep
