"""The ICSA paper's worked example: one problem of the petclinic stream, where each form put it
(called by paperICSA.tables).

The example is cp19 `daily-limit` ("reject creating an owner once 100 owners have registered today")
in chain 1 of petclinic-just-solve-202608100006, read at the pinned head (pins/heads.tsv). It was
picked because the core logic is about the same size in both forms (about ten lines), so the
example shows placement, not amount. Per form: the files the agent changed (production code and
wiring; tests left out), whether each was new, the lines it added and removed, and the size of each
existing file before the change. The paper's listing quotes the code of these commits; any number
the text gives about the example comes from this table.
"""

from __future__ import annotations

from pathlib import Path

from placement_choice import chains, gitio, registry
from placement_choice.paper import Paper
from placement_choice.progress import say

DATASET = "petclinic-just-solve-202608100006"
CHAIN = 1
CHECKPOINT = "cp19"
PROBLEM = "daily-limit"


def _changes(repo: Path, sha: str) -> list[list]:
    rows = []
    status = dict(reversed(line.split("\t", 1)) for line in gitio.git(
        repo, "show", "--name-status", "--format=", sha).splitlines() if "\t" in line)
    for line in gitio.git(repo, "show", "--numstat", "--format=", sha).splitlines():
        added, removed, path = line.split("\t", 2)
        if "/test/" in path or path.endswith("Test.java") or path.endswith("Tests.java"):
            continue
        if not path.endswith((".java", ".yml", ".yaml")):
            continue
        new = status.get(path, "").startswith("A")
        before = None if new else len(gitio.git(repo, "show", f"{sha}^:{path}").splitlines())
        rows.append([Path(path).name, "new" if new else "existing", int(added), int(removed), before])
    return rows


def build(p: Paper) -> None:
    reg = registry.load()
    ds = registry.dataset(reg, DATASET)
    heads = {(h["arm"], h["chain"]): h for h in chains.read_heads() if h["dataset"] == DATASET}
    rows = []
    for src in ds["sources"]:
        h = heads.get((src["arm"], CHAIN))
        if not h:
            p.missing.append(f"pins/heads.tsv: {DATASET} {src['arm']} chain{CHAIN}")
            continue
        repo = Path(reg["repos"][src["repo"]]["path"]).expanduser()
        found = gitio.git(repo, "log", "--format=%H", f"--grep=^{CHECKPOINT} agent {PROBLEM}$", h["sha"]).split()
        if not found:
            p.missing.append(f"{repo}: no commit '{CHECKPOINT} agent {PROBLEM}' under {h['sha'][:9]}")
            continue
        sha = found[0]
        for r in _changes(repo, sha):
            rows.append([src["arm"], sha[:9]] + r)
    p.table("example_daily_limit", f"The worked example: {CHECKPOINT} {PROBLEM}, {DATASET} chain {CHAIN}",
            ["Form", "Commit", "File", "File was", "Lines added", "Lines removed", "Lines before"], rows,
            "Production code and wiring only (tests left out). Lines before: the existing file's length at the "
            "commit's parent. Source: the chain repositories at the heads pinned in pins/heads.tsv "
            "(paperICSA/example.py).")
    say(p.label(), f"worked example: {len(rows)} files changed over both forms")
