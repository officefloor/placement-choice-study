"""The second ICSA paper's worked example: one problem of the petclinic stream as the agent solved it
under three conditions, and what the controller came to call (called by paperICSA.tables).

The example is cp38 `email-blocklist` ("refuse an owner whose email is from a disposable domain") in
chain 1, read at the pinned heads (pins/heads.tsv): Spring under the cohesion prompt, Spring under
the cost formula, and OfficeFloor (under the cohesion prompt). Three outputs:

1. ``example_email_blocklist``: per condition, the files the agent changed (production code and
   wiring; tests left out), whether each was new, and the lines added and removed.
2. ``example_email_blocklist_code.md``: the code of those commits (the diff of the same files), which
   the listings of paper2.tex's figure quote, trimmed. The trimming is by hand, so it is checked:
   every line of each listing must be found in the lines its commit added (white space and braces
   ignored, ``...`` standing for anything left out, comment lines skipped). The file states the
   outcome, and names each line not found. Under each commit's code is the agent's own report of
   the change, as the harness recorded it.
3. ``example_controller_calls``: under the cohesion prompt Spring's new classes are called, so the
   caller collects the calls. Per chain of that analysis, at its head: how many of the classes born
   in the chain the owner controller's file names; and for chain 1, the classes born in the chain
   that the controller's ``createOwner`` method calls (on the class, or through a field or variable
   of the controller declared with that type).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from paperICSA import example, interceptors
from placement_choice import chains, gitio, paths, registry
from placement_choice.paper import Paper
from placement_choice.progress import say

CHAIN = 1
CHECKPOINT = "cp38"
PROBLEM = "email-blocklist"
COHESION = "petclinic-cohesion-prompt-202609160027"
FORMULA = "petclinic-impact_gated-202609010045"
#: (the figure's heading in paper2.tex, data set, arm)
EXAMPLES = (
    ("Spring, asked to keep code cohesive", COHESION, "spring"),
    ("Spring, told the cost formula", FORMULA, "spring"),
    ("OfficeFloor", COHESION, "officefloor"),
)
TEX = paths.ROOT / "paperICSA" / "paper2.tex"
FIGURE = r"\label{fig:example}"
CONTROLLER = "OwnerRestControllerV1.java"
METHOD = "createOwner"

_SQUEEZE = re.compile(r"[\s{}]+")
_RECEIVER = re.compile(r"(?<![\w.])(?:this\s*\.\s*)?([A-Za-z_]\w*)\s*\.\s*\w+\s*\(")
_DECLARED = re.compile(r"\b([A-Z]\w*)(?:<[^;=(){}]*>)?\s+([a-z_]\w*)\s*[;=,)]")


def _is_code(path: str) -> bool:
    if "/test/" in path or path.endswith(("Test.java", "Tests.java")):
        return False
    return path.endswith((".java", ".yml", ".yaml"))


def _commit(repo: Path, head: str) -> str | None:
    found = gitio.git(repo, "log", "--format=%H", f"--grep=^{CHECKPOINT} agent {PROBLEM}$", head).split()
    return found[0] if found else None


def _diff(repo: Path, sha: str) -> str:
    """The commit's diff of production code and wiring (no author or date: the files only)."""
    files = [f for f in gitio.git(repo, "show", "--name-only", "--format=", sha).splitlines() if _is_code(f)]
    return gitio.git(repo, "show", "--format=", "--no-color", sha, "--", *files) if files else ""


def added_lines(diff: str) -> str:
    return "\n".join(line[1:] for line in diff.splitlines() if line.startswith("+") and not line.startswith("+++"))


def listings(tex: str) -> dict[str, list[str]]:
    """heading -> the lines of the listings under it, in the figure of paper2.tex that holds FIGURE."""
    end = tex.index(FIGURE)
    fig = tex[tex.rindex(r"\begin{figure}", 0, end):end]
    out: dict[str, list[str]] = {}
    current = None
    for part in re.split(r"(\\textbf\{[^}]*\}|\\begin\{lstlisting\}(?:\[[^\]]*\])?.*?\\end\{lstlisting\})", fig, flags=re.S):
        if part.startswith(r"\textbf{"):
            current = part[len(r"\textbf{"):-1]
            out.setdefault(current, [])
        elif part.startswith(r"\begin{lstlisting}") and current is not None:
            body = re.sub(r"^\\begin\{lstlisting\}(?:\[[^\]]*\])?", "", part)[:-len(r"\end{lstlisting}")]
            out[current] += [line for line in body.splitlines() if line.strip()]
    return out


def not_found(lines: list[str], added: str) -> list[str]:
    """The listing lines that are not in the added code: white space and braces ignored, ``...``
    standing for anything, comment lines skipped."""
    hay = _SQUEEZE.sub("", added)
    missing = []
    for line in lines:
        if line.strip().startswith("//"):
            continue
        pieces = [_SQUEEZE.sub("", piece) for piece in line.split("...")]
        at = 0
        for piece in pieces:
            at = hay.find(piece, at) if piece else at
            if at < 0:
                missing.append(line.strip())
                break
            at += len(piece)
    return missing


def method_body(source: str, name: str) -> str | None:
    """The body of the method declared with ``name`` (comments removed), or None."""
    text = interceptors._COMMENT.sub("", source)
    m = re.search(r"[\w>\]]\s+" + re.escape(name) + r"\s*\([^)]*\)\s*(?:throws\s+[\w.,\s]+)?\{", text)
    if not m:
        return None
    depth, i = 1, m.end()
    while i < len(text) and depth:
        depth += {"{": 1, "}": -1}.get(text[i], 0)
        i += 1
    return text[m.end():i - 1]


def calls(source: str, body: str, born: set[str]) -> dict[str, list]:
    """class -> [how it is reached, number of calls], for the classes of ``born`` that ``body`` calls:
    on the class itself, or on a field or variable that ``source`` declares with that type."""
    typed = {var: cls for cls, var in _DECLARED.findall(interceptors._COMMENT.sub("", source))}
    out: dict[str, list] = {}
    for receiver in _RECEIVER.findall(body):
        cls, how = (receiver, "on the class") if receiver in born else (typed.get(receiver), "through a field or variable")
        if cls in born:
            out.setdefault(cls, [how, 0])[1] += 1
    return out


def _report(repo: Path, head: str) -> list[str]:
    """The agent's own report of the example's change, as the harness recorded it beside the change
    (evolve-results/capture/<checkpoint>.json, agent.result_text), quoted whole."""
    path = f"evolve-results/capture/{CHECKPOINT}.json"
    if not gitio.ok(repo, "cat-file", "-e", f"{head}:{path}"):
        return []
    text = ((json.loads(gitio.show(repo, head, path)).get("agent") or {}).get("result_text") or "").strip()
    if not text:
        return []
    return [f"The agent's own report of this change ({path}, agent.result_text):", ""] \
        + [f"> {line}".rstrip() for line in text.splitlines()] + [""]


def _examples(p: Paper, reg: dict, heads: dict) -> None:
    rows, code, checked, failed = [], [], 0, []
    tex = listings(TEX.read_text())
    p.inputs["paper2.tex (the figure's listings)"] = TEX
    for heading, dataset, arm in EXAMPLES:
        h = heads.get((dataset, arm, CHAIN))
        if not h:
            p.missing.append(f"pins/heads.tsv: {dataset} {arm} chain{CHAIN}")
            continue
        repo = Path(reg["repos"][h["repo"]]["path"]).expanduser()
        sha = _commit(repo, h["sha"])
        if not sha:
            p.missing.append(f"{repo}: no commit '{CHECKPOINT} agent {PROBLEM}' under {h['sha'][:9]}")
            continue
        rows += [[heading, sha[:9]] + r for r in example._changes(repo, sha)]
        diff = _diff(repo, sha)
        code += [f"## {heading}", "", f"{dataset}, {arm} chain {CHAIN}, commit {sha[:9]}.", "", "```diff", diff, "```", ""]
        code += _report(repo, h["sha"])
        lines = tex.get(heading)
        if lines is None:
            failed.append(f"{heading}: no such heading in the figure")
            continue
        checked += sum(1 for line in lines if not line.strip().startswith("//"))
        failed += [f"{heading}: `{line}`" for line in not_found(lines, added_lines(diff))]
    p.table("example_email_blocklist",
            f"The second paper's worked example: {CHECKPOINT} {PROBLEM}, chain {CHAIN}",
            ["Condition", "Commit", "File", "File was", "Lines added", "Lines removed", "Lines before"], rows,
            "Production code and wiring only (tests left out). Lines before: the existing file's length at the "
            "commit's parent. The code is in example_email_blocklist_code.md. Source: the chain repositories at "
            "the heads pinned in pins/heads.tsv (paperICSA/example_prompts.py).")
    verdict = (f"**Listing check: all {checked} lines of the figure's listings in paperICSA/paper2.tex are in the "
               "lines these commits added.**" if not failed else
               f"**Listing check FAILED: {len(failed)} of {checked} lines of the figure's listings in "
               "paperICSA/paper2.tex are not in the lines these commits added:**\n\n"
               + "\n".join(f"- {f}" for f in failed))
    md = p.out / "example_email_blocklist_code.md"
    md.write_text("\n".join(
        [f"# The code of the second paper's worked example: {CHECKPOINT} {PROBLEM}, chain {CHAIN}", "",
         "The diff of each commit's production code and wiring (tests left out), from the chain repositories at "
         "the heads pinned in pins/heads.tsv (paperICSA/example_prompts.py). The figure's listings quote these, "
         "trimmed by hand; each listing line is checked against the lines its commit added (white space and "
         "braces ignored, `...` standing for anything left out, comment lines skipped).", "", verdict, ""] + code) + "\n")
    p.written.append(md)
    say(p.label(), f"worked example (prompts): {len(rows)} files changed; listing check: "
        + (f"all {checked} lines found" if not failed else f"WARNING: {len(failed)} of {checked} lines NOT found "
           f"(see {md.name})"))


def _controller(p: Paper, reg: dict, heads: dict) -> None:
    rows, detail, named_counts = [], [], []
    for (dataset, arm, chain), h in sorted(heads.items(), key=lambda kv: kv[0][2]):
        if dataset != COHESION or arm != "spring":
            continue
        f = paths.RESULTS / "measure" / dataset / f"{arm}-chain{chain}" / "placements.csv"
        if not f.exists():
            p.missing.append(f"results/measure/{dataset}/{arm}-chain{chain}/placements.csv")
            continue
        repo = Path(reg["repos"][h["repo"]]["path"]).expanduser()
        born = {interceptors.simple(cls) for cls in interceptors.born(f)}
        path = next((x for x in gitio.ls(repo, h["sha"], interceptors.MAIN) if x.endswith("/" + CONTROLLER)), None)
        if path is None:
            p.missing.append(f"{repo}: no {CONTROLLER} at {h['sha'][:9]}")
            continue
        source = gitio.show(repo, h["sha"], path)
        words = set(re.findall(r"\b[A-Z]\w*", interceptors._COMMENT.sub("", source)))
        named = len(born & words)
        named_counts.append(named)
        body = method_body(source, METHOD)
        called = calls(source, body, born) if body is not None else None
        rows.append([chain, len(born), named, len(called) if called is not None else None,
                     sum(n for _, n in called.values()) if called is not None else None])
        if chain == CHAIN and called is not None:
            detail = [f"{cls} ({how}, {n})" for cls, (how, n) in sorted(called.items())]
    note = ("Spring under the cohesion prompt (" + COHESION + "), each chain at its pinned head. New classes: the "
            "classes born with new lines in the chain (placements.csv: class_new and placed; each once, by its own "
            f"name). Named by the controller: how many of them {CONTROLLER} has as a word outside comments. Called "
            f"in {METHOD}: the new classes that the controller's method `{METHOD}` calls, on the class itself or "
            "through a field or variable the controller declares with that type; calls: the number of such calls. "
            f"A dash: the chain's controller has no method of that name. Chain {CHAIN} is the paper's example; its "
            f"called classes: {', '.join(detail) or 'none read'}. Source: results/measure/" + COHESION
            + "/spring-chain<n>/placements.csv and the chain repositories at the heads pinned in pins/heads.tsv "
            "(paperICSA/example_prompts.py).")
    p.table("example_controller_calls", "What the owner controller came to call under the cohesion prompt (Spring)",
            ["Chain", "New classes", "Named by the controller", f"Called in {METHOD}", "... calls"], rows, note)
    if named_counts:
        say(p.label(), f"controller: names {min(named_counts)} to {max(named_counts)} of a chain's new classes "
            f"over {len(named_counts)} chains")


def build(p: Paper) -> None:
    reg = registry.load()
    for n in (COHESION, FORMULA):
        registry.dataset(reg, n)  # the lock, as everywhere
    heads = {(h["dataset"], h["arm"], h["chain"]): h for h in chains.read_heads()
             if h["dataset"] in (COHESION, FORMULA)}
    _examples(p, reg, heads)
    _controller(p, reg, heads)
