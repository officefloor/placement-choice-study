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
    by_chain = []  # table 5 by chain: what each chain opened, so a share over the chains can be seen in each
    for n, h, f in todo:
        repo = Path(reg["repos"][h["repo"]]["path"]).expanduser()
        key, any_here = (n, h["arm"]), False
        own: dict[str, int] = {}
        own_who: dict[str, int] = {}
        for cls, path in born(f).items():
            commit = birth(repo, h["sha"], path)
            k = "not read" if commit is None else kind(gitio.show(repo, commit, path), simple(cls))
            counts[key][k] = counts[key].get(k, 0) + 1
            own[k] = own.get(k, 0) + 1
            any_here = any_here or k in KINDS
            if commit is not None:
                w = named(repo, commit, path, simple(cls))
                who[key][w] = who[key].get(w, 0) + 1
                own_who[w] = own_who.get(w, 0) + 1
        with_any[key].append(any_here)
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
    say(p.label(), f"new classes sorted by kind: {sum(sum(c.values()) for c in counts.values())} over "
        f"{len(todo)} chains")
    return told
