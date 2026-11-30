"""Agent chains: their checkpoints and their pinned heads. (Endpoints and handlers are no longer
read: PLAN.md §3, §11 row 7.)

A chain is a branch of a stack's repository. Each checkpoint k is a commit ``cpNN agent <id>`` (the
agent's change), followed by ``cpNN reset <id>`` (the harness's capture). The change of checkpoint k
is the diff from the agent commit's parent to the agent commit, in the production Java. A checkpoint
with a reset commit and no agent commit is a no-op (the agent changed nothing).

Heads: the petclinic chains are read at the commits placement-gravity-study recorded (its
results/heads.tsv), so phase 1 measures exactly what the exploration did. A confirmatory chain is
pinned from its remote, after the lock lets it be read, all of a data set's chains or none.
"""

from __future__ import annotations

import csv
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

import yaml

from . import gitio, paths, registry
from .progress import Progress, phase

JAVA_SRC = "src/main/java/"
WIRING = "src/main/resources/officefloor/"
AGENT = re.compile(r"^cp(\d+) agent (\S+)$")
RESET = re.compile(r"^cp(\d+) reset (\S+)$")
HEAD_FIELDS = ["dataset", "role", "arm", "frontend", "run", "strategy", "chain", "repo", "branch", "sha"]
PREDECESSOR_HEADS = Path("~/placement-gravity-study/results/heads.tsv").expanduser()


@dataclass
class Checkpoint:
    cp: int
    rule: str
    commit: str
    parent: str
    noop: bool = False


def checkpoints(repo: Path, branch: str, base_ref: str) -> list[Checkpoint]:
    base = gitio.git(repo, "merge-base", branch, base_ref).strip()
    agents, resets = {}, {}
    for line in gitio.git(repo, "log", "--reverse", "--format=%H %P %s", f"{base}..{branch}").splitlines():
        sha, rest = line.split(" ", 1)
        parent, subject = rest.split(" ", 1)
        if m := AGENT.match(subject):
            agents[int(m.group(1))] = Checkpoint(int(m.group(1)), m.group(2), sha, parent.split()[0])
        elif m := RESET.match(subject):
            resets[int(m.group(1))] = (m.group(2), parent.split()[0])
    for cp, (rule, parent) in resets.items():
        if cp not in agents:
            agents[cp] = Checkpoint(cp, rule, parent, parent, noop=True)
    return [agents[k] for k in sorted(agents)]


# ---- roots of a stack ----

def roots(repo: dict) -> dict:
    """The production Java root and the OfficeFloor wiring root. A ``layout: stack`` repository
    declares its backend root in stack.yaml at base_ref."""
    if repo.get("layout") != "stack":
        return {"java_src": JAVA_SRC, "wiring_root": WIRING}
    text = gitio.show(repo["path"], repo["base_ref"], "stack.yaml")
    return roots_from_stack(yaml.safe_load(text) or {})


def roots_from_stack(doc: dict) -> dict:
    backend = (doc.get("layers") or {}).get("backend") or {}
    root = str(backend.get("root") or "").strip().strip("/")
    if not root:
        raise ValueError("stack.yaml declares no backend root")
    wiring = WIRING
    for g in backend.get("config_globs") or []:
        if m := re.match(r"([^*{]*officefloor)/", str(g)):
            wiring = m.group(1).strip("/") + "/"
            break
    return {"java_src": root + "/", "wiring_root": wiring}


# ---- the wiring: which classes OfficeFloor injects, and its endpoints ----

_CLASS = re.compile(r"\s*class:\s*([\w.$]+)")


def _simple(name: str) -> str:
    return name.split(".")[-1].split("$")[-1]


def wired_types(repo: Path, rev: str, root: str = WIRING) -> set[str]:
    """The simple names of the classes the OfficeFloor wiring at rev declares: their public methods
    are functions whose parameters the framework injects."""
    out = set()
    for f in gitio.ls(repo, rev, root):
        if f.endswith((".yml", ".yaml")):
            for line in gitio.show(repo, rev, f).splitlines():
                if m := _CLASS.match(line.split("#", 1)[0]):
                    out.add(_simple(m.group(1)))
    return out


# ---- heads ----

def branch_of(repo: dict, source: dict, n: int | str) -> str:
    return repo["branch"].format(run=source["run"], strategy=source["strategy"], arm=source["arm"], chain=n)


def read_heads(path: Path = paths.HEADS) -> list[dict]:
    if not path.exists():
        return []
    with path.open() as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    for r in rows:
        r["chain"] = int(r["chain"])
    return rows


def write_heads(rows: list[dict], path: Path = paths.HEADS) -> None:
    """Replace the rows of the data sets given, keep the others. A head once recorded is never
    replaced by another commit: a chain is read once, at the head it had."""
    names = {r["dataset"] for r in rows}
    was = {(r["dataset"], r["arm"], r["run"], r["chain"]): r["sha"] for r in read_heads(path)}
    for r in rows:
        old = was.get((r["dataset"], r["arm"], r["run"], r["chain"]))
        if old and old != r["sha"]:
            raise SystemExit(f"{r['dataset']}: {r['branch']} was pinned at {old[:9]} and is now {r['sha'][:9]}. "
                             "A pinned head is not replaced; a dated amendment removes the row if it must be.")
    keep = [r for r in read_heads(path) if r["dataset"] not in names]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=HEAD_FIELDS, delimiter="\t", lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(sorted(keep + rows, key=lambda r: (r["dataset"], r["arm"], r["run"], r["chain"])))


def pin_from_predecessor(reg: dict, ds: dict, source: Path = PREDECESSOR_HEADS) -> list[dict]:
    """The heads placement-gravity-study recorded for this data set (exploration only), each checked to
    be present in the local clone (fetched from its branch where not)."""
    if ds["role"] != "exploration":
        raise SystemExit(f"{ds['name']}: only exploration data are pinned from the predecessor's heads")
    with source.open() as f:
        old = [r for r in csv.DictReader(f, delimiter="\t") if r["analysis"] == ds["name"]]
    excluded = set(ds.get("exclude_chains") or [])
    rows = []
    for r in old:
        if r.get("excluded") == "True" or int(r["chain"]) in excluded:
            continue
        repo = reg["repos"][r["repo"]]
        if not gitio.has_commit(repo["path"], r["sha"]):
            branch = r["branch"].removeprefix("origin/")
            subprocess.run(["git", "-C", str(repo["path"]), "fetch", "--quiet", "origin",
                            f"+refs/heads/{branch}:refs/remotes/origin/{branch}"], check=True)
        if not gitio.has_commit(repo["path"], r["sha"]):
            raise SystemExit(f"{ds['name']}: {r['sha'][:9]} ({r['branch']}) is not in {repo['path']}")
        rows.append({"dataset": ds["name"], "role": ds["role"], "arm": r["arm"], "frontend": r.get("frontend", ""),
                     "run": r["run"], "strategy": r["strategy"], "chain": int(r["chain"]), "repo": r["repo"],
                     "branch": r["branch"], "sha": r["sha"]})
    if not rows:
        raise SystemExit(f"{ds['name']}: the predecessor recorded no heads for it")
    return rows


def remote_chains(repo: dict, source: dict) -> dict[int, tuple[str, str]]:
    out = subprocess.run(["git", "ls-remote", "--heads", repo["remote"], branch_of(repo, source, "*")],
                         check=True, capture_output=True, text=True).stdout
    rx = re.compile("^" + re.escape(branch_of(repo, source, "CHAINNUMBER")).replace("CHAINNUMBER", r"(\d+)") + "$")
    found = {}
    for line in out.splitlines():
        sha, ref = line.split("\t")
        if m := rx.match(ref.removeprefix("refs/heads/")):
            found[int(m.group(1))] = (ref.removeprefix("refs/heads/"), sha)
    return found


def pin_from_remote(reg: dict, ds: dict) -> list[dict]:
    """Every chain the data set names, each complete, or none (the lock is checked first)."""
    registry.unlock(reg, ds["name"], ds["role"])
    rows = []
    wanted_n = len(ds.get("chains") or []) * len(ds["sources"])
    prog = Progress(f"pin {ds['name']}", total=wanted_n or None, unit="chains fetched and checked", every=0)
    for s in ds["sources"]:
        repo = reg["repos"][s["repo"]]
        if not (repo["path"] / ".git").exists():
            repo["path"].parent.mkdir(parents=True, exist_ok=True)
            with phase(f"pin {ds['name']}", f"cloning {s['repo']}", kind="clone"):
                subprocess.run(["git", "clone", "--quiet", "--no-checkout", repo["remote"], str(repo["path"])], check=True)
        found = remote_chains(repo, s)
        wanted = ds.get("chains") or sorted(found)
        missing = sorted(set(wanted) - set(found))
        if missing:
            raise SystemExit(f"{ds['name']}: {s['run']} has no chain {missing} yet; nothing is read until all are pushed")
        for n in wanted:
            branch, sha = found[n]
            gitio.git(repo["path"], "fetch", "--quiet", "origin", f"+refs/heads/{branch}:refs/remotes/origin/{branch}")
            if ds.get("complete_at"):
                done = [c.cp for c in checkpoints(repo["path"], sha, repo["base_ref"])]
                if not done or max(done) < ds["complete_at"]:
                    raise SystemExit(f"{ds['name']}: {branch} stops before checkpoint {ds['complete_at']}; "
                                     "nothing is read until every chain is complete")
            rows.append({"dataset": ds["name"], "role": ds["role"], "arm": s["arm"], "frontend": s.get("frontend", ""),
                         "run": s["run"], "strategy": s["strategy"], "chain": n, "repo": s["repo"],
                         "branch": f"origin/{branch}", "sha": sha})
            prog.step(note=f"{s['run']} chain {n}")
    prog.done()
    return rows
