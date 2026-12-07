"""Freedom of placement and old code disturbed, per analysis and form (exploration only).

    python -m placement_choice.freedom [--dataset NAME ...] [--draws N] [--seed N]

A reading set beside the model, for the question the class count cannot answer: how free was each
placement, and how much code that was already there had to be opened to fit a new problem? It is
counted in units that mean the same in both forms, and the wiring files (OfficeFloor's flow
configuration) are counted with the Java, so a form cannot look undisturbed by keeping its edits in a
file that is not a class.

Two sources, per chain:

1. **Lines, from git** (each unit's parent to its commit, at the commits in the chain's measured
   ``units.csv``; production files only, tests left out). A file is ``java`` (production Java),
   ``wiring`` (under the form's wiring root) or ``other`` (the rest of the main tree: the API
   contract, the database schema; both forms have them, and they are reported apart). For each: the
   lines added in new files, the lines added to files that were already there, and the lines of
   files already there that are gone after the change (deleted or rewritten: a rewritten line is one
   line removed and one added). A renamed file is the same file. The lines gone are also split into
   those of whole files deleted and those removed or rewritten in files that stayed, and set against
   the lines added (a form that writes more may disturb more).
2. **Methods and bindings, from the measured ``placements.csv``**: where the added code went (a new
   class, a new method of an existing class, an existing method), the existing methods opened, and
   forced. Forced is read four ways side by side, over placements into classes that already existed:
   the code binds a member of its class (the plan's reading); no other class could have held it; it
   used a parameter the framework fills; and either of the first and third (the ceiling were a
   filled parameter counted as a binding, which it is not: any method can ask for the same parameter).

Each measure is a number per chain; an analysis's value per form is the mean over its chains, and the
difference between the forms carries a 95% interval from resampling chains (the cluster bootstrap).

Refuses any data set whose role is not ``exploration``. Writes ``results/freedom/``: ``units.csv``,
``chains.csv``, ``summary.csv``, ``REPORT.md`` and the manifest.
"""

from __future__ import annotations

import argparse
import csv
from collections import Counter
from pathlib import Path

import numpy as np

from . import chains, gitio, manifest, measure, paths, registry, tools
from .model.data import arms_of
from .progress import Progress, say

OUT = paths.RESULTS / "freedom"
LABEL = "freedom"
KINDS = ("java", "wiring", "other")
PLACED = ("java", "wiring")     # where a form puts a problem's logic and its flow; `other` is reported apart
TOP = 3


# ---------------------------------------------------------------- lines, from git

def parse_diff(text: str) -> list[dict]:
    """``git diff --raw --numstat -M -z`` as rows: path, the path before (a rename), status (A, M, D,
    R), lines added and removed. A binary file has no line counts and is left out."""
    tok = text.split("\0")
    status: dict[str, tuple[str, str]] = {}       # path after -> (status letter, path before)
    rows = []
    i = 0
    while i < len(tok):
        t = tok[i]
        if t.startswith(":"):
            s = t.split()[-1][0]
            if s in "RC":
                status[tok[i + 2]] = ("R" if s == "R" else "A", tok[i + 1] if s == "R" else tok[i + 2])
                i += 3
            else:
                status[tok[i + 1]] = (s, tok[i + 1])
                i += 2
        elif t.count("\t") >= 2:
            a, r, p = t.split("\t", 2)
            if p == "":
                p = tok[i + 2]
                i += 3
            else:
                i += 1
            if a == "-":
                continue
            s, before = status.get(p, ("M", p))
            rows.append({"path": p, "before": before, "status": s, "added": int(a), "removed": int(r)})
        else:
            i += 1
    return rows


def kind_of(path: str, java_src: str, wiring_root: str) -> str | None:
    """java, wiring, other (the rest of the main tree), or None (tests, build files, documents)."""
    if tools._TEST.search(path):
        return None
    if path.startswith(java_src):
        return "java" if path.endswith(".java") else None
    if wiring_root and path.startswith(wiring_root):
        return "wiring"
    main = java_src[: -len("java/")] if java_src.endswith("java/") else None
    return "other" if main and path.startswith(main) else None


def unit_lines(repo: Path, parent: str, commit: str, java_src: str, wiring_root: str) -> list[dict]:
    rows = parse_diff(gitio.git(repo, "diff", "--raw", "--numstat", "-M", "-z", parent, commit))
    for r in rows:
        r["kind"] = kind_of(r["path"], java_src, wiring_root)
    return [r for r in rows if r["kind"]]


# ---------------------------------------------------------------- one chain

def _b(x) -> bool:
    return str(x) == "True"


def _read(path: Path) -> list[dict]:
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


UNIT_FIELDS = (["dataset", "arm", "chain", "cp", "problem", "type"]
               + [f"{k}_{v}" for k in KINDS for v in ("files_new", "files_existing", "added_new", "added_existing",
                                                      "removed_existing", "removed_deleted")]
               + ["pos_new_class", "pos_new_method", "pos_existing_method", "methods_opened", "methods_edited",
                  "intrusions", "placements_existing_class", "forced", "forced_necessity", "handed", "forced_or_handed"])


def chain_units(d: Path, repo: Path, java_src: str, wiring_root: str) -> tuple[list[dict], dict[str, Counter]]:
    """Per unit of the chain (no-ops left out) its counts, and per file the lines it received over
    the chain: ``born`` (in the change that created it) and ``later`` (once it was there)."""
    by_cp: dict[int, list[dict]] = {}
    for p in _read(d / "placements.csv"):
        by_cp.setdefault(int(p["cp"]), []).append(p)
    files = {"born": Counter(), "later": Counter()}
    out = []
    for u in _read(d / "units.csv"):
        if _b(u["noop"]):
            continue
        row = {"cp": int(u["cp"]), "problem": u.get("problem", ""), "type": u.get("type", "")}
        row.update({f: 0 for f in UNIT_FIELDS[6:]})
        for r in unit_lines(repo, u["parent"], u["commit"], java_src, wiring_root):
            k = r["kind"]
            if r["status"] == "A":
                row[f"{k}_files_new"] += 1
                row[f"{k}_added_new"] += r["added"]
            else:
                row[f"{k}_files_existing"] += 1
                row[f"{k}_added_existing"] += r["added"]
                row[f"{k}_removed_existing"] += r["removed"]
                if r["status"] == "D":
                    row[f"{k}_removed_deleted"] += r["removed"]
            if k in PLACED:
                if r["before"] != r["path"]:                     # a renamed file keeps what it received
                    for c in files.values():
                        if r["before"] in c:
                            c[r["path"]] += c.pop(r["before"])
                if r["status"] != "D" and r["added"]:
                    files["born" if r["status"] == "A" else "later"][r["path"]] += r["added"]
        for p in by_cp.get(row["cp"], []):
            if _b(p["replacement"]):                             # moved code is no placement and no edit
                continue
            added, removed = int(p["added"]), int(p["removed"])
            if _b(p["placed"]):
                where = "new_class" if _b(p["class_new"]) else "new_method" if _b(p["host_new"]) else "existing_method"
                row[f"pos_{where}"] += added
                if not _b(p["class_new"]):
                    handed = int(p["params_injected"] or 0) > 0
                    row["placements_existing_class"] += 1
                    row["forced"] += _b(p["forced"])
                    row["forced_necessity"] += _b(p["forced_necessity"])
                    row["handed"] += handed
                    row["forced_or_handed"] += _b(p["forced"]) or handed
            if not _b(p["host_new"]) and (added or removed):
                row["methods_opened"] += 1
                row["methods_edited"] += int(p["edits"]) > 0 or removed > 0
                row["intrusions"] += _b(p["intrudes"])
        out.append(row)
    return out, files


# ---------------------------------------------------------------- the measures of a chain

MEASURES = [  # key, group, what (as the report prints it)
    ("added", "amount", "lines added per problem (Java and wiring)"),
    ("wiring_added_share", "amount", "share of the added lines that are wiring"),
    ("removed", "old code disturbed", "old lines removed or rewritten per problem (Java and wiring)"),
    ("removed_java", "old code disturbed", "... in Java alone"),
    ("removed_wiring", "old code disturbed", "... in wiring alone"),
    ("removed_deleted", "old code disturbed", "... in whole files deleted"),
    ("removed_in_place", "old code disturbed", "... in files that stayed (removed or rewritten in place)"),
    ("removed_per_added", "old code disturbed", "old lines removed or rewritten per line added"),
    ("removed_in_place_per_added", "old code disturbed", "... in files that stayed, per line added"),
    ("removed_additive", "old code disturbed", "... per additive problem (one that changes no earlier rule)"),
    ("removed_mutative", "old code disturbed", "... per mutative problem (one that changes earlier rules)"),
    ("additive_disturbing", "old code disturbed", "share of additive problems that removed or rewrote any old line"),
    ("into_existing", "old code disturbed", "share of added lines put into files already there"),
    ("files_opened", "old code disturbed", "existing files opened per problem (Java and wiring)"),
    ("wiring_touched", "old code disturbed", "share of problems that changed an existing wiring file"),
    ("methods_opened", "methods", "existing methods opened per problem"),
    ("methods_edited", "methods", "existing methods with lines edited or removed, per problem"),
    ("pos_new_class", "methods", "share of added code going into a new class"),
    ("pos_new_method", "methods", "share of added code going into a new method of an existing class"),
    ("pos_existing_method", "methods", "share of added code going into an existing method"),
    ("forced", "forced", "share of placements into existing classes that bind a member of the class (the plan's forced)"),
    ("forced_necessity", "forced", "... that no other class could have held"),
    ("handed", "forced", "... that used a parameter the framework fills"),
    ("forced_or_handed", "forced", "... forced, or used a filled parameter (the ceiling)"),
    ("top1", "concentration of lines", "share of all added lines in the file that received most (wiring counted)"),
    ("top3", "concentration of lines", f"share of all added lines in the {TOP} files that received most"),
    ("top3_later", "concentration of lines",
     f"the same over lines added to files already there (births cannot enter): top {TOP}"),
    ("files", "concentration of lines", "files that received lines"),
]


def _ratio(a: float, b: float) -> float | None:
    return a / b if b else None


def _top(c: Counter, n: int) -> float | None:
    return _ratio(sum(v for _, v in c.most_common(n)), sum(c.values()))


def chain_measures(units: list[dict], files: dict[str, Counter]) -> dict[str, float | None]:
    n = len(units)
    if not n:
        return {}
    tot = lambda f, rows=units: sum(r[f] for r in rows)
    placed = lambda v, rows=units: sum(r[f"{k}_{v}"] for r in rows for k in PLACED)
    added = placed("added_new") + placed("added_existing")
    additive = [r for r in units if r["type"] == "additive"]
    mutative = [r for r in units if r["type"] == "mutative"]
    pos = tot("pos_new_class") + tot("pos_new_method") + tot("pos_existing_method")
    in_existing = tot("placements_existing_class")
    every = files["born"] + files["later"]
    return {
        "added": added / n,
        "wiring_added_share": _ratio(tot("wiring_added_new") + tot("wiring_added_existing"), added),
        "removed": placed("removed_existing") / n,
        "removed_java": tot("java_removed_existing") / n,
        "removed_wiring": tot("wiring_removed_existing") / n,
        "removed_deleted": placed("removed_deleted") / n,
        "removed_in_place": (placed("removed_existing") - placed("removed_deleted")) / n,
        "removed_per_added": _ratio(placed("removed_existing"), added),
        "removed_in_place_per_added": _ratio(placed("removed_existing") - placed("removed_deleted"), added),
        "removed_additive": _ratio(placed("removed_existing", additive), len(additive)),
        "removed_mutative": _ratio(placed("removed_existing", mutative), len(mutative)),
        "additive_disturbing": _ratio(sum(1 for r in additive if sum(r[f"{k}_removed_existing"] for k in PLACED)),
                                      len(additive)),
        "into_existing": _ratio(placed("added_existing"), added),
        "files_opened": placed("files_existing") / n,
        "wiring_touched": sum(1 for r in units if r["wiring_files_existing"]) / n,
        "methods_opened": tot("methods_opened") / n,
        "methods_edited": tot("methods_edited") / n,
        "pos_new_class": _ratio(tot("pos_new_class"), pos),
        "pos_new_method": _ratio(tot("pos_new_method"), pos),
        "pos_existing_method": _ratio(tot("pos_existing_method"), pos),
        "forced": _ratio(tot("forced"), in_existing),
        "forced_necessity": _ratio(tot("forced_necessity"), in_existing),
        "handed": _ratio(tot("handed"), in_existing),
        "forced_or_handed": _ratio(tot("forced_or_handed"), in_existing),
        "top1": _top(every, 1),
        "top3": _top(every, TOP),
        "top3_later": _top(files["later"], TOP),
        "files": float(len(every)),
    }


# ---------------------------------------------------------------- an analysis: the forms side by side

def _mean(xs: list[float]) -> float | None:
    return float(np.mean(xs)) if xs else None


def difference(a: list[float], b: list[float], draws: int, rng: np.random.Generator) -> dict:
    """Mean of ``a`` minus mean of ``b`` with its 95% interval, chains resampled within each form."""
    if not a or not b:
        return {"diff": None, "lo": None, "hi": None}
    x, y = np.asarray(a, float), np.asarray(b, float)
    d = (x[rng.integers(0, len(x), (draws, len(x)))].mean(axis=1)
         - y[rng.integers(0, len(y), (draws, len(y)))].mean(axis=1))
    lo, hi = np.percentile(d, [2.5, 97.5])
    return {"diff": float(x.mean() - y.mean()), "lo": float(lo), "hi": float(hi)}


def summarise(chain_rows: list[dict], arms: list[str], draws: int, rng: np.random.Generator) -> list[dict]:
    out = []
    for key, group, what in MEASURES:
        vals = {a: [r[key] for r in chain_rows if r["arm"] == a and r.get(key) is not None] for a in arms}
        row = {"measure": key, "group": group, "what": what}
        for a in arms:
            row[a] = _mean(vals[a])
            row[f"{a}_chains"] = len(vals[a])
        row.update(difference(vals[arms[0]], vals[arms[1]], draws, rng) if len(arms) == 2
                   else {"diff": None, "lo": None, "hi": None})
        out.append(row)
    return out


# ---------------------------------------------------------------- the report

def short(name: str) -> str:
    return name.removeprefix("petclinic-")


def fmt(v) -> str:
    return "" if v is None else f"{v:.2f}"


def side(r: dict) -> int:
    """+1 where the interval of the difference lies above zero, -1 below, 0 where it holds zero."""
    if r["lo"] is None:
        return 0
    return 1 if r["lo"] > 0 else -1 if r["hi"] < 0 else 0


def report(summaries: dict[str, list[dict]], arms: list[str], skipped: list[str], draws: int) -> str:
    a, b = arms
    names = list(summaries)
    L = ["# Freedom of placement and old code disturbed (exploration, post hoc)", "",
         f"Generated by `python -m placement_choice.freedom` from the measured chains (`results/measure/`) and "
         f"their commits. {a} against {b}; each value is the mean over the analysis's chains; the difference "
         f"({a} minus {b}) carries a 95% interval from {draws} resamplings of the chains. Wiring files are "
         "counted with the Java. The definitions are in the module's notes (`placement_choice/freedom.py`). "
         "Nothing here was fixed before the data were read: it is a lead, not a result.", ""]
    L += ["## Over the analyses", "",
          f"Ranges over the {len(names)} analyses, and the number of analyses whose interval lies on each side.", "",
          f"| Measure | {a} | {b} | {a} higher | {b} higher | neither |", "|---|---|---|---|---|---|"]
    group = None
    for i, (key, g, what) in enumerate(MEASURES):
        if g != group:
            group = g
            L.append(f"| **{g}** | | | | | |")
        rows = [summaries[n][i] for n in names]
        rng_of = lambda arm: (lambda v: f"{min(v):.2f} to {max(v):.2f}" if v else "")(
            [r[arm] for r in rows if r[arm] is not None])
        s = [side(r) for r in rows]
        L.append(f"| {what} | {rng_of(a)} | {rng_of(b)} | {s.count(1)} | {s.count(-1)} | {s.count(0)} |")
    group = None
    for i, (key, g, what) in enumerate(MEASURES):
        if g != group:
            group = g
            L += ["", f"## {g.capitalize()}"]
        L += ["", f"**{what}** (`{key}`)", "", f"| Analysis | {a} | {b} | {a} − {b} [95%] | Chains |", "|---|---|---|---|---|"]
        for n in names:
            r = summaries[n][i]
            d = "" if r["diff"] is None else f"{r['diff']:.2f} [{r['lo']:.2f}, {r['hi']:.2f}]"
            L.append(f"| {short(n)} | {fmt(r[a])} | {fmt(r[b])} | {d} | {r[f'{a}_chains']}, {r[f'{b}_chains']} |")
    if skipped:
        L += ["", "## Not read", ""] + [f"- {s}" for s in skipped]
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------- main

def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dataset", nargs="*", help="default: every measured exploration data set of chains")
    ap.add_argument("--draws", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()
    reg = registry.load()
    names = args.dataset or [n for n in registry.names(reg, role="exploration", kind="chains")
                             if (measure.OUT / n).exists()]
    sets = []
    for n in names:
        ds = registry.dataset(reg, n)       # the lock, as everywhere
        if ds["role"] != "exploration" or ds["kind"] != "chains":
            raise SystemExit(f"{n}: role {ds['role']!r}, kind {ds['kind']!r}; this reads exploration chains only")
        sets.append(ds)
    if not sets:
        raise SystemExit("no measured exploration chains: run step 04 first")
    arms = arms_of(sets[0])
    if len(arms) != 2 or any(arms_of(ds) != arms for ds in sets):
        raise SystemExit(f"the data sets must share the same two forms (found {[arms_of(ds) for ds in sets]})")
    heads = chains.read_heads()
    todo, skipped = [], []
    for ds in sets:
        for h in heads:
            if h["dataset"] != ds["name"] or h["chain"] in (ds.get("exclude_chains") or []):
                continue
            d = measure.chain_dir(h)
            if (d / "units.csv").exists() and (d / "placements.csv").exists():
                todo.append((ds, h, d))
            else:
                skipped.append(f"{ds['name']} {h['arm']} chain{h['chain']}: not measured ({d.relative_to(paths.ROOT)})")
    say(LABEL, f"{len(sets)} analyses, {len(todo)} chains; a git diff per problem, a few seconds a chain")
    rng = np.random.default_rng(args.seed)
    unit_rows, chain_rows = [], []
    prog = Progress(LABEL, len(todo), "chains")
    for ds, h, d in todo:
        repo = reg["repos"][h["repo"]]
        roots = chains.roots(repo)
        units, files = chain_units(d, Path(repo["path"]).expanduser(), roots["java_src"], roots["wiring_root"])
        ident = {"dataset": ds["name"], "arm": h["arm"], "chain": h["chain"]}
        unit_rows += [{**ident, **u} for u in units]
        chain_rows.append({**ident, "problems": len(units), **chain_measures(units, files)})
        prog.step(note=f"{short(ds['name'])} {h['arm']} chain{h['chain']}")
    prog.done()
    summaries, summary_rows = {}, []
    for ds in sets:
        rows = [r for r in chain_rows if r["dataset"] == ds["name"]]
        if not rows:
            continue
        summaries[ds["name"]] = summarise(rows, arms, args.draws, rng)
        summary_rows += [{"dataset": ds["name"], **r} for r in summaries[ds["name"]]]
    OUT.mkdir(parents=True, exist_ok=True)
    measure.write_csv(OUT / "units.csv", unit_rows, UNIT_FIELDS)
    measure.write_csv(OUT / "chains.csv", chain_rows, ["dataset", "arm", "chain", "problems"] + [m[0] for m in MEASURES])
    measure.write_csv(OUT / "summary.csv", summary_rows)
    (OUT / "REPORT.md").write_text(report(summaries, arms, skipped, args.draws))
    manifest.write(OUT, "freedom", inputs={**{f"measure/{ds['name']}": measure.OUT / ds["name"] for ds in sets},
                                           "heads": paths.HEADS},
                   seeds={"bootstrap": args.seed}, settings={"draws": args.draws, "top": TOP, "datasets": list(summaries)},
                   extra={"skipped": skipped})
    for s in skipped:
        say(LABEL, f"WARNING: {s}")
    say(LABEL, f"report: {(OUT / 'REPORT.md').relative_to(paths.ROOT)}")


if __name__ == "__main__":
    main()
