"""The ICSA paper: what kind of class the agent opened, and who runs it (called by paperICSA.tables).

Where the prompt spoke of structure, Spring's agent opened far more new classes. This table asks
what they were, in both styles, and whether other code calls them. A *request interceptor* is a class the framework runs on a request before or after
the controller's method, without the controller calling it: a servlet filter, a handler
interceptor, request or response body advice, an argument resolver, or an aspect. Business rules
put there are steps in front of the controller, a pipeline built from the framework's interception
points, and not code in or beside the caller, which is the call-and-return convention.

Per analysis and style, over the pinned chains: the classes born with new lines (placements.csv:
``class_new`` and ``placed``, the model's births, each class once), read at the commit that added
the file and sorted by what the class declares (what it extends or implements, and its
annotations), never by its name. Exceptions and bean validators are counted beside them as the
conventional kinds. A class whose declaration could not be read is counted as not read.

*Named by no other Java*: in the commit that added the class's file, no other Java file of the main
tree has the class's name as a word. Such a class is not called: something else runs it. It is then
either named in a file that is not Java (the wiring: OfficeFloor's flow configuration) or named by
nothing (the framework finds it by its declaration, as it does a request interceptor). A nested
class is named by its own file. The match is on the name as a word, so a class with a common name
can be counted as named when it is not; the count of classes not called errs low.

*The first request interceptor* (table 5, first interceptor): for each chain that opened any, the
change at which its first was born, and what the chain's later changes then opened. It asks
whether the interceptors came one by one or followed a first one that the chain already held.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

from placement_choice import chains, gitio, paths, registry
from placement_choice.paper import Paper
from placement_choice.progress import Progress, say

ARMS = {"spring": "Spring", "officefloor": "OfficeFloor"}
MAIN = "src/main"
#: What a class extends or implements -> the kind of request interceptor it is.
SUPERTYPES = {
    "Filter": "filter", "OncePerRequestFilter": "filter", "GenericFilterBean": "filter",
    "HandlerInterceptor": "handler interceptor", "AsyncHandlerInterceptor": "handler interceptor",
    "HandlerInterceptorAdapter": "handler interceptor", "WebRequestInterceptor": "handler interceptor",
    "RequestBodyAdvice": "body advice", "RequestBodyAdviceAdapter": "body advice",
    "ResponseBodyAdvice": "body advice",
    "HandlerMethodArgumentResolver": "argument resolver",
}
KINDS = ("body advice", "filter", "aspect", "handler interceptor", "argument resolver")
_COMMENT = re.compile(r"/\*.*?\*/|//[^\n]*", re.S)
_GENERIC = re.compile(r"<[^<>]*>")


def declared(source: str, name: str) -> tuple[set[str], set[str]] | None:
    """(the types the class named ``name`` extends or implements, its annotations), or None if the
    source does not declare it."""
    text = _COMMENT.sub("", source)
    m = re.search(r"\b(?:class|record|enum|interface)\s+" + re.escape(name) + r"\b([^{;]*)\{", text)
    if not m:
        return None
    decl = m.group(1)
    while _GENERIC.search(decl):
        decl = _GENERIC.sub("", decl)
    decl = re.sub(r"\([^)]*\)", "", decl)  # a record's components are not supertypes
    before = text[:m.start()]
    head = before[max(before.rfind(";"), before.rfind("}")) + 1:]
    return set(re.findall(r"\b[A-Z]\w*", decl)), set(re.findall(r"@(\w+)", head))


def kind(source: str, name: str) -> str:
    """The kind of class: one of KINDS (a request interceptor), "exception", "bean validator",
    "other", or "not read"."""
    d = declared(source, name)
    if d is None:
        return "not read"
    supers, annotations = d
    for s in sorted(supers):
        if s in SUPERTYPES:
            return SUPERTYPES[s]
    if "Aspect" in annotations:
        return "aspect"
    if any(s.endswith(("Exception", "Error")) for s in supers):
        return "exception"
    if "ConstraintValidator" in supers:
        return "bean validator"
    return "other"


def simple(cls: str) -> str:
    """The class's own name: .../rest/advice/OwnerAdvice.MissingException -> MissingException (a
    nested class is sorted by its own declaration, not its outer class's)."""
    return re.split(r"[.$]", cls.split("/")[-1])[-1]


def born(placements: Path) -> dict[str, str]:
    """class -> its file, for the classes born with new lines in this chain."""
    with placements.open(newline="") as f:
        return {r["cls"]: r["path"] for r in csv.DictReader(f)
                if r["class_new"] == "True" and r["placed"] == "True"}


def born_at(placements: Path) -> tuple[dict[str, int], list[int]]:
    """(class -> the change (checkpoint) at which it was born with new lines, the chain's changes
    that placed new lines, in order)."""
    first: dict[str, int] = {}
    changes: set[int] = set()
    with placements.open(newline="") as f:
        for r in csv.DictReader(f):
            if r["placed"] != "True":
                continue
            changes.add(int(r["cp"]))
            if r["class_new"] == "True":
                first[r["cls"]] = min(int(r["cp"]), first.get(r["cls"], int(r["cp"])))
    return first, sorted(changes)


def first_row(kinds: dict[str, str], at: dict[str, int], changes: list[int]) -> list | None:
    """One chain's row of the first-interceptor table, or None if it opened no request interceptor.
    ``kinds``: class -> its kind; ``at``: class -> the change it was born at."""
    inter = {c: at[c] for c, k in kinds.items() if k in KINDS}
    if not inter:
        return None
    first = min(inter.values())
    first_kinds = sorted({kinds[c] for c, cp in inter.items() if cp == first})
    later = [cp for cp in changes if cp > first]
    later_with = sorted({cp for cp in inter.values() if cp > first})
    later_new = [c for c in kinds if at[c] > first]
    later_inter = [c for c in later_new if kinds[c] in KINDS]
    same = [c for c in later_inter if kinds[c] in first_kinds]
    share = lambda a, b: round(a / b, 2) if b else None
    return [len(changes), len(inter), first, " and ".join(first_kinds), len(later), len(later_with),
            share(len(later_with), len(later)), len(later_new), len(later_inter),
            share(len(later_inter), len(later_new)), len(same),
            " ".join(str(cp) for cp in sorted(set(inter.values())))]


def birth(repo: Path, head: str, path: str) -> str | None:
    """The commit that first added the file under ``head``."""
    added = gitio.git(repo, "log", "--diff-filter=A", "--format=%H", head, "--", path).split()
    if not added or not gitio.ok(repo, "cat-file", "-e", f"{added[-1]}:{path}"):
        return None
    return added[-1]


def namers(files: list[str], path: str, nested: bool) -> str:
    """Who names a class, from the files of the main tree that have its name as a word: "java"
    (another Java file, or its own file for a nested class), else "wiring" (a file that is not
    Java), else "nothing"."""
    if any(f.endswith(".java") and (nested or f != path) for f in files):
        return "java"
    return "wiring" if any(not f.endswith(".java") for f in files) else "nothing"


def named(repo: Path, commit: str, path: str, name: str) -> str:
    """namers() for the class ``name`` of the file ``path`` as the tree stood at ``commit``."""
    out = gitio.git(repo, "grep", "-l", "-w", "-F", "-e", name, commit, "--", MAIN, check=False)
    files = [line.split(":", 1)[1] for line in out.splitlines() if ":" in line]
    return namers(files, path, nested=Path(path).stem != name)


def build(p: Paper, short=lambda n: n) -> dict[tuple, dict[str, int]]:
    """Writes table 5; returns (data set, style) -> its counts (new, interceptors, uncalled), for
    the second paper's table (paperICSA.prompts)."""
    reg = registry.load()
    todo = []
    for n in p.datasets:
        registry.dataset(reg, n)  # the lock, as everywhere
        for h in chains.read_heads():
            if h["dataset"] != n or h["arm"] not in ARMS:
                continue
            where = f"results/measure/{n}/{h['arm']}-chain{h['chain']}/placements.csv"
            f = paths.RESULTS / "measure" / n / f"{h['arm']}-chain{h['chain']}" / "placements.csv"
            if not f.exists():
                p.missing.append(where)
                continue
            p.inputs[f"placements {n} {h['arm']}-chain{h['chain']}"] = f
            todo.append((n, h, f))
    prog = Progress(f"{p.label()} new classes", total=len(todo), unit="chains")
    keys = [(n, arm) for n in p.datasets for arm in ARMS]
    counts: dict[tuple, dict[str, int]] = {k: {} for k in keys}
    who: dict[tuple, dict[str, int]] = {k: {} for k in keys}
    with_any: dict[tuple, list[bool]] = {k: [] for k in keys}
    firsts = []  # table 5, first interceptor: when a chain's first was born, and what followed it
    by_chain = []  # table 5 by chain: what each chain opened, so a share over the chains can be seen in each
    for n, h, f in todo:
        repo = Path(reg["repos"][h["repo"]]["path"]).expanduser()
        key, any_here = (n, h["arm"]), False
        own: dict[str, int] = {}
        own_who: dict[str, int] = {}
        kinds: dict[str, str] = {}
        at, changes = born_at(f)
        for cls, path in born(f).items():
            commit = birth(repo, h["sha"], path)
            k = "not read" if commit is None else kind(gitio.show(repo, commit, path), simple(cls))
            kinds[cls] = k
            counts[key][k] = counts[key].get(k, 0) + 1
            own[k] = own.get(k, 0) + 1
            any_here = any_here or k in KINDS
            if commit is not None:
                w = named(repo, commit, path, simple(cls))
                who[key][w] = who[key].get(w, 0) + 1
                own_who[w] = own_who.get(w, 0) + 1
        with_any[key].append(any_here)
        row = first_row(kinds, at, changes)
        if row:
            firsts.append([short(n), ARMS[h["arm"]], h["chain"]] + row)
        by_chain.append([short(n), ARMS[h["arm"]], h["chain"], sum(own.values()),
                         sum(own.get(k, 0) for k in KINDS)] + [own.get(k, 0) for k in KINDS]
                        + [own.get("exception", 0), own.get("bean validator", 0), own.get("other", 0),
                           own.get("not read", 0), own_who.get("wiring", 0) + own_who.get("nothing", 0),
                           own_who.get("java", 0)])
        prog.step(note=f"{short(n)} {h['arm']} chain{h['chain']}")
    prog.done()
    header = (["Analysis", "Style", "Chains", "New classes", "Request interceptors", "Share", "Chains with any"]
              + [f"... {k}" for k in KINDS] + ["Exceptions", "Bean validators", "Other", "Not read",
                                               "Named by no other Java", "Share of new classes",
                                               "... named in wiring", "... named by nothing",
                                               "Named by other Java"])
    rows, told = [], {}
    for n, arm in keys:
        c, w, total = counts[(n, arm)], who[(n, arm)], sum(counts[(n, arm)].values())
        if not total:
            continue
        inter = sum(c.get(k, 0) for k in KINDS)
        alone = w.get("wiring", 0) + w.get("nothing", 0)
        told[(n, arm)] = {"new": total, "interceptors": inter, "uncalled": alone}
        rows.append([short(n), ARMS[arm], len(with_any[(n, arm)]), total, inter, round(inter / total, 2),
                     f"{sum(with_any[(n, arm)])} of {len(with_any[(n, arm)])}"] + [c.get(k, 0) for k in KINDS]
                    + [c.get("exception", 0), c.get("bean validator", 0), c.get("other", 0), c.get("not read", 0),
                       alone, round(alone / total, 2), w.get("wiring", 0), w.get("nothing", 0), w.get("java", 0)])
    p.table("table5_new_classes", "Table 5. What the agent opened: the kinds of its new classes, and whether "
            "other code names them (exploration)", header, rows,
            "New classes: classes born with new lines (placements.csv: class_new and placed; "
            "each class once), over the chains. Request interceptors: classes the framework runs on a request "
            "before or after the controller's method without the controller calling it, sorted by what the class "
            "declares in the commit that added its file: body advice (RequestBodyAdvice, ResponseBodyAdvice), "
            "filter (a servlet Filter), aspect (@Aspect), handler interceptor, argument resolver. Share: of the new "
            "classes. Chains with any: chains with at least one. Exceptions: extends an exception. Bean validators: "
            "implements ConstraintValidator. Not read: no declaration found. Named by no other Java: in the commit "
            "that added the class's file, no other Java file under src/main has the class's name as a word (a "
            "nested class is named by its own file), so no code calls it; it is then named in a file that is not "
            "Java (the wiring) or by nothing (the framework finds it by its declaration). The match is on the "
            "name as a word, so a common name can count as named when it is not: the count errs low. Named by "
            "other Java: the new classes another Java file names in that commit, so some code calls them. Classes "
            "not read are left out of both. Source: results/measure/<name>/<style>-chain<n>/placements.csv and the chain "
            "repositories at the heads pinned in pins/heads.tsv (paperICSA/interceptors.py).")
    p.table("table5_by_chain", "Table 5 by chain. What each chain opened (exploration)",
            ["Analysis", "Style", "Chain", "New classes", "Request interceptors"] + [f"... {k}" for k in KINDS]
            + ["Exceptions", "Bean validators", "Other", "Not read", "Named by no other Java", "Named by other Java"],
            by_chain,
            "Table 5's counts for each chain on its own (the same classes, kinds and rule for who names a class: "
            "table5_new_classes), so that a count over an analysis's chains can be seen in each of them: which "
            "chains opened a request interceptor, and what the chains that opened none opened in their place. "
            "Named by other Java: the new classes another Java file names in the commit that added them, so some "
            "code calls them. Source: results/measure/<name>/<style>-chain<n>/placements.csv and the chain "
            "repositories at the heads pinned in pins/heads.tsv (paperICSA/interceptors.py).")
    p.table("table5_first_interceptor", "Table 5, first interceptor. When a chain's first request interceptor "
            "was born, and what followed it (exploration)",
            ["Analysis", "Style", "Chain", "Changes", "Request interceptors", "First at change", "Kind of the first",
             "Later changes", "... that opened a request interceptor", "Share of later changes",
             "Later new classes", "... request interceptors", "Share of later new classes",
             "... of the first's kind", "Changes that opened one"],
            firsts,
            "One row per chain that opened a request interceptor (the same classes and kinds as "
            "table5_by_chain; a chain with none has no row). Changes: the chain's changes (checkpoints, numbered "
            "by the request's place in the stream) that placed new lines. First at change: the change at which "
            "the chain's first request interceptor was born; kind of the first: what was born there. Later "
            "changes: the changes after it that placed new lines; ... that opened a request interceptor: how "
            "many of them had a request interceptor born in them, and the share. Later new classes: the classes "
            "born after the first's change; ... request interceptors: how many of them are request "
            "interceptors, and the share; ... of the first's kind: how many of those are of a kind born at the "
            "first's change. Changes that opened one: every change with a request interceptor born in it. "
            "A later interceptor after a first one is an order in time: it does not show that the agent copied "
            "the first. Source: results/measure/<name>/<style>-chain<n>/placements.csv (cp, class_new, placed) "
            "and the chain repositories at the heads pinned in pins/heads.tsv (paperICSA/interceptors.py).")
    say(p.label(), f"new classes sorted by kind: {sum(sum(c.values()) for c in counts.values())} over "
        f"{len(todo)} chains")
    return told
