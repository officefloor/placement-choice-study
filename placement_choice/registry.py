"""runs.yaml, and the lock on the confirmatory data (PLAN.md §8.3).

Every step reaches a data set through ``dataset(reg, name)`` or ``sample(reg, name)``. Both refuse a
data set whose role is ``confirmation`` unless the registration tag exists and is an ancestor of the
commit being run, and while files the registration freezes have uncommitted changes. Nothing else in
the package opens a data set's repositories, samples or measured tables by another route.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import yaml

from . import paths

ROLES = ("exploration", "confirmation")
KINDS = ("chains", "history")
#: What the registration freezes: a change to any after the tag is a dated amendment.
FROZEN = ["PLAN.md", "runs.yaml", "requirements.txt", "setup.sh", "instrument", "refactor",
          "placement_choice", "R"]


class Locked(SystemExit):
    """Raised when a step reaches for confirmatory data before the registration."""


def load(path: Path | None = None) -> dict:
    reg = yaml.safe_load((path or paths.REGISTRY).read_text())
    for r in reg.get("repos", {}).values():
        r["path"] = Path(r["path"]).expanduser()
    for s in reg.get("streams", {}).values():
        s["repo"] = Path(s["repo"]).expanduser()
    validate(reg)
    return reg


def validate(reg: dict) -> None:
    names = [d["name"] for d in reg["datasets"]]
    if len(names) != len(set(names)):
        raise ValueError("runs.yaml: a data set name is used twice")
    for name, s in reg.get("samples", {}).items():
        if s.get("role") not in ROLES:
            raise ValueError(f"sample {name}: role must be one of {ROLES}")
    for d in reg["datasets"]:
        if d.get("role") not in ROLES:
            raise ValueError(f"{d['name']}: role must be one of {ROLES}")
        if d.get("kind") not in KINDS:
            raise ValueError(f"{d['name']}: kind must be one of {KINDS}")
        if d["kind"] == "history":
            s = reg["samples"].get(d["sample"])
            if s is None:
                raise ValueError(f"{d['name']}: unknown sample {d['sample']!r}")
            if s["role"] != d["role"]:
                raise ValueError(f"{d['name']}: role differs from its sample's")
            continue
        if d["stream"] not in reg["streams"]:
            raise ValueError(f"{d['name']}: unknown stream {d['stream']!r}")
        if len({s["arm"] for s in d["sources"]}) < 2:
            raise ValueError(f"{d['name']}: a chains data set compares at least two arms")
        if d.get("extra_form") not in (None, "C", "D"):
            raise ValueError(f"{d['name']}: extra_form must be C or D (its first arm is the extra form)")
        for s in d["sources"]:
            if s["repo"] not in reg["repos"]:
                raise ValueError(f"{d['name']}: unknown repo {s['repo']!r}")
    for key, paper in (reg.get("papers") or {}).items():
        for name in list(paper.get("tests") or {}) + list(paper.get("also") or []):
            if name not in names:
                raise ValueError(f"papers {key}: unknown data set {name!r}")
            if dict((d["name"], d) for d in reg["datasets"])[name]["role"] != "confirmation":
                raise ValueError(f"papers {key}: {name} is not a confirmation data set")


# ---- the lock ----

def registered(tag: str, root: Path | None = None) -> bool:
    """Whether the registration tag exists and the commit being run descends from it."""
    root = root or paths.ROOT
    tags = subprocess.run(["git", "-C", str(root), "tag", "-l", tag], capture_output=True,
                          text=True).stdout.split()
    if tag not in tags:
        return False
    return subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", tag, "HEAD"],
                          capture_output=True).returncode == 0


def uncommitted(root: Path | None = None) -> list[str]:
    """Frozen files with uncommitted changes."""
    root = root or paths.ROOT
    out = subprocess.run(["git", "-C", str(root), "status", "--porcelain", "--", *FROZEN],
                         capture_output=True, text=True).stdout
    return sorted(line[3:] for line in out.splitlines())


def unlock(reg: dict, name: str, role: str, root: Path | None = None) -> None:
    """Refuse confirmatory data before the registration (PLAN.md §8.3)."""
    if role == "exploration":
        return
    tag = reg["registration_tag"]
    if not registered(tag, root):
        raise Locked(f"{name}: LOCKED. Its role is confirmation, and the registration tag {tag} does "
                     f"not exist or is not an ancestor of HEAD. Nothing of it is fetched, measured, "
                     f"fitted, simulated or listed before the plan is registered (PLAN.md §8.3).")
    dirty = uncommitted(root)
    if dirty:
        raise Locked(f"{name}: frozen files have uncommitted changes ({', '.join(dirty)}). "
                     "Commit them as a dated amendment (PLAN.md §11) first.")


def dataset(reg: dict, name: str, root: Path | None = None) -> dict:
    """The data set ``name``, if the lock lets it be read."""
    found = [d for d in reg["datasets"] if d["name"] == name]
    if not found:
        raise SystemExit(f"no data set {name!r} in runs.yaml")
    d = found[0]
    unlock(reg, name, d["role"], root)
    return d


def sample(reg: dict, name: str, root: Path | None = None) -> dict:
    """The sample ``name``, if the lock lets it be read."""
    if name not in reg.get("samples", {}):
        raise SystemExit(f"no sample {name!r} in runs.yaml")
    s = reg["samples"][name]
    unlock(reg, f"sample {name}", s["role"], root)
    return s


def names(reg: dict, role: str | None = None, kind: str | None = None) -> list[str]:
    """Data set names by role and kind (names only: listing names reads nothing of the data)."""
    return [d["name"] for d in reg["datasets"]
            if (role is None or d["role"] == role) and (kind is None or d["kind"] == kind)]


def model(reg: dict) -> dict:
    return dict(reg.get("model") or {})
