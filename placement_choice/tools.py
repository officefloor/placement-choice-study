"""The pinned Java tools, by subprocess: the instrument (``instrument/Pull.java``), RefactoringMiner
(``refactor/``), CK and PMD. Each returns parsed records; none decides anything about the study."""

from __future__ import annotations

import csv
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

from . import paths

#: Right-side locations of RefactoringMiner findings that hold moved or restructured code.
MOVED = {
    "extracted code to extracted method declaration", "extracted method invocation",
    "inlined code in target method declaration", "extracted variable declaration",
    "statement with the name of the extracted variable", "statement with the initializer of the inlined variable",
    "pipeline code", "loop code", "inverted conditional", "new variable declaration",
    "split method declaration", "merged method declaration",
}
VALUE_RENAMES = re.compile(
    r"^(?:Rename Variable|Rename Parameter|Localize Parameter|Parameterize Variable|"
    r"Replace Variable With Attribute|Parameterize Attribute) (\w+) : .*? to (\w+) : ")
FIELD_RENAME = re.compile(r"^Rename Attribute (\w+) : .*? to (\w+) : ")
METHOD_NAME = re.compile(r"(\w+)\(")
SAME_METHOD_LEFT = {"original method declaration", "source method declaration before extraction",
                    "target method declaration before inline"}
_TEST = re.compile(r"(^|/)(src/test|tests?|testing|it|androidTest|jmh)(/|$)", re.I)


def production(path: str) -> bool:
    """A production Java file: a .java file not under a test directory."""
    return path.endswith(".java") and not _TEST.search(path)


def java(*args: str, heap_mb: int | None = None) -> None:
    cmd = ["java"] + ([f"-Xmx{heap_mb}m"] if heap_mb else []) + list(args)
    p = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    if p.returncode != 0:
        raise RuntimeError(f"{' '.join(cmd[:4])} ... failed ({p.returncode}):\n{p.stderr[-3000:]}")


def jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]


# ---- the instrument ----

def pull(manifest: Path, hints: Path, out: Path) -> list[dict]:
    """Per unit and host: added, removed and moved positions, the line facts, and the bindings of the
    added code (the members of its class it uses)."""
    java("-cp", paths.INSTRUMENT_CP, "Pull", str(manifest), str(hints), str(out))
    return jsonl(out)


def places(listing: Path, out: Path) -> list[dict]:
    """Per unit and file of a tree: its classes (fields, injected types, supers) and methods (calls,
    types, access)."""
    java("-cp", paths.INSTRUMENT_CP, "Pull", "--places", str(listing), str(out))
    return jsonl(out)


def shape(listing: Path, out: Path) -> list[dict]:
    """Per unit and method of a tree: positions, SinewSlim's length and assessment, junction counts."""
    java("-cp", paths.INSTRUMENT_CP, "Pull", "--shape", str(listing), str(out))
    return jsonl(out)


# ---- RefactoringMiner ----

def refactorings(repo: Path, units: list[tuple[str, str]], out: Path) -> list[dict]:
    if not units:
        return []
    listing = out.with_suffix(".tsv")
    listing.write_text("".join(f"{u}\t{c}\n" for u, c in units))
    java("-cp", paths.REFACTOR_CP, "Refactorings", str(repo), str(listing), str(out))
    return jsonl(out)


def hints(found: dict) -> list[str]:
    """The instrument's hint lines for one unit's RefactoringMiner findings: the same method or type
    before and after, renames (applied to the before version first), and moved code (not new)."""
    unit, out = found["unit"], []
    mid = lambda loc: (loc["startLine"] + loc["endLine"]) // 2
    for r in found["refactorings"]:
        left = [l for l in r["leftSideLocations"] if production(l["filePath"])]
        right = [l for l in r["rightSideLocations"] if production(l["filePath"])]
        if not left and not right:
            continue
        kind, desc = r["type"], r["description"]
        lm = [l for l in left if l["codeElementType"] == "METHOD_DECLARATION"]
        rm = [l for l in right if l["codeElementType"] == "METHOD_DECLARATION"]
        if kind in ("Extract Method", "Inline Method", "Extract And Move Method"):
            lm = [l for l in lm if l["description"] in SAME_METHOD_LEFT]
            rm = [l for l in rm if "after extraction" in l["description"] or "after inline" in l["description"]]
        if len(lm) == 1 and len(rm) == 1 and kind != "Split Method":
            out.append(f"{unit}\tmethod\t{lm[0]['filePath']}\t{mid(lm[0])}\t{rm[0]['filePath']}\t{mid(rm[0])}")
        lt = [l for l in left if l["codeElementType"] == "TYPE_DECLARATION"]
        rt = [l for l in right if l["codeElementType"] == "TYPE_DECLARATION"]
        if len(lt) == 1 and len(rt) == 1 and kind in ("Rename Class", "Move Class", "Move And Rename Class",
                                                      "Change Type Declaration Kind"):
            out.append(f"{unit}\ttype\t{lt[0]['filePath']}\t{lt[0]['startLine']}\t{rt[0]['filePath']}\t{rt[0]['startLine']}")
        if m := VALUE_RENAMES.match(desc):
            decl = next((l for l in right if "declaration" in l["description"]), right[0] if right else None)
            if decl:
                out.append(f"{unit}\trename\tvalue\t{decl['filePath']}\t{decl['startLine']}\t{m.group(1)}\t{m.group(2)}")
        elif m := FIELD_RENAME.match(desc):
            if right:
                out.append(f"{unit}\trename\tfield\t{right[0]['filePath']}\t{right[0]['startLine']}\t{m.group(1)}\t{m.group(2)}")
        elif kind in ("Rename Method", "Move And Rename Method") and lm and rm:
            a = METHOD_NAME.search(lm[0].get("codeElement") or "")
            b = METHOD_NAME.search(rm[0].get("codeElement") or "")
            if a and b and a.group(1) != b.group(1):
                out.append(f"{unit}\trename\tmember\t-\t0\t{a.group(1)}\t{b.group(1)}")
        elif kind in ("Rename Class", "Move And Rename Class") and lt and rt:
            a = (lt[0].get("codeElement") or "").split(".")[-1]
            b = (rt[0].get("codeElement") or "").split(".")[-1]
            if a and b and a != b:
                out.append(f"{unit}\trename\tmember\t-\t0\t{a}\t{b}")
        for l in right:
            if l["description"] in MOVED:
                out.append(f"{unit}\tmoved\t{l['filePath']}\t{l['startLine']}\t{l['endLine']}")
    return out


# ---- CK and PMD: the literature's class metrics ----

_DECL = re.compile(r"\b(?:class|interface|enum|record)\s+([A-Za-z_$][\w$]*)")


def _num(x) -> float | None:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if v == v and v >= 0 else None        # CK writes NaN and -1 for "not applicable"


def ck(tree: Path) -> dict[tuple[str, str], dict] | None:
    """(path, simple class name) -> CK's class metrics. None if CK did not run."""
    jar = paths.LIB / "ck.jar"
    if not jar.is_file() or not any(tree.rglob("*.java")):
        return None
    with tempfile.TemporaryDirectory(prefix="ck_") as out:
        p = subprocess.run(["java", "-jar", str(jar), str(tree), "false", "0", "false", out + os.sep],
                           capture_output=True, text=True)
        f = Path(out) / "class.csv"
        if p.returncode != 0 or not f.is_file():
            return None
        res = {}
        with f.open(encoding="utf-8", errors="replace") as fh:
            for r in csv.DictReader(fh):
                key = (os.path.relpath(r["file"], tree), re.split(r"[.$]", r["class"])[-1])
                res.setdefault(key, {"ck_cbo": _num(r["cbo"]), "ck_wmc": _num(r["wmc"]), "ck_rfc": _num(r["rfc"]),
                                     "ck_lcom_star": _num(r["lcom*"]), "ck_tcc": _num(r["tcc"]),
                                     "ck_fanin": _num(r.get("fanin")), "ck_fanout": _num(r.get("fanout"))})
        return res


def pmd(tree: Path) -> dict[tuple[str, str], dict] | None:
    """(path, simple class name) -> PMD's verdicts for one tree: GodClass and DataClass (Lanza and
    Marinescu 2006, their thresholds). None if PMD did not run."""
    out = pmd_many({"t": tree})
    return None if out is None else out.get("t", {})


def pmd_many(trees: dict[str, Path]) -> dict[str, dict[tuple[str, str], dict]] | None:
    """``pmd`` over many trees in one run (one JVM): unit -> (path, class) -> verdicts."""
    binary = paths.LIB / "pmd" / "bin" / "pmd"
    ruleset = paths.ROOT / "instrument" / "pmd-metrics.xml"
    files = [p for t in trees.values() for p in sorted(Path(t).rglob("*.java"))]
    if not binary.is_file():
        return None
    if not files:
        return {u: {} for u in trees}
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as fl:
        fl.write("\n".join(str(p.resolve()) for p in files) + "\n")
    try:
        p = subprocess.run([str(binary), "check", "-f", "json", "-R", str(ruleset), "--no-fail-on-violation",
                            "--no-progress", "--no-cache", "--file-list", fl.name], capture_output=True, text=True)
    finally:
        os.unlink(fl.name)
    if p.returncode != 0:
        return None
    try:
        doc = json.loads(p.stdout or "{}")
    except json.JSONDecodeError:
        return None
    roots = {u: Path(t).resolve() for u, t in trees.items()}
    res: dict[str, dict[tuple[str, str], dict]] = {u: {} for u in trees}
    for f in doc.get("files", []):
        full = Path(f["filename"]).resolve()
        unit = next((u for u, r in roots.items() if full.is_relative_to(r)), None)
        if unit is None:
            continue
        path = str(full.relative_to(roots[unit]))
        try:
            src = full.read_text(errors="replace").splitlines()
        except OSError:
            continue
        for v in f["violations"]:
            if v["rule"] not in ("GodClass", "DataClass"):
                continue
            line = v["beginline"]
            m = _DECL.search(src[line - 1]) if 0 < line <= len(src) else None
            if m:
                r = res[unit].setdefault((path, m.group(1)), {"pmd_god_class": False, "pmd_data_class": False})
                r["pmd_god_class" if v["rule"] == "GodClass" else "pmd_data_class"] = True
    return res


def ck_many(trees: dict[str, Path], workers: int = 4) -> dict[str, dict | None]:
    """``ck`` over many trees, ``workers`` at a time."""
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(workers) as ex:
        return dict(zip(trees, ex.map(lambda t: ck(Path(t)), trees.values())))
