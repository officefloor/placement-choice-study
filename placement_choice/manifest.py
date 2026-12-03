"""The manifest every step writes beside its outputs (PLAN.md §8.2): the step, the command, this
study's commit (and whether the tree was clean), the pinned tools, the seeds, the settings, and a
hash of every input read and every output written. A number quoted in a lab note names the file it
came from; the manifest beside that file says how it was made."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import platform
import subprocess
import sys
from pathlib import Path

from . import paths

NAME = "manifest.json"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def tree_hash(path: Path) -> str:
    """One hash for a file or every file under a directory (names and contents, sorted)."""
    path = Path(path)
    if path.is_file():
        return sha256(path)
    h = hashlib.sha256()
    for f in sorted(p for p in path.rglob("*") if p.is_file() and p.name != NAME):
        h.update(str(f.relative_to(path)).encode())
        h.update(sha256(f).encode())
    return h.hexdigest()


def commit(root: Path | None = None) -> dict:
    root = root or paths.ROOT
    run = lambda *a: subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True).stdout.strip()
    return {"commit": run("rev-parse", "HEAD"), "dirty": bool(run("status", "--porcelain")),
            "tags": run("tag", "--points-at", "HEAD").split()}


def tools() -> dict:
    out = {"python": platform.python_version()}
    for jar in ("officefloorslim.jar", "ck.jar"):
        p = paths.LIB / jar
        if p.exists():
            out[jar] = sha256(p)
    pull = paths.ROOT / "instrument" / "Pull.java"
    if pull.exists():
        out["Pull.java"] = sha256(pull)
    try:
        from importlib.metadata import version
        for pkg in ("numpy", "scipy", "pandas", "statsmodels"):
            out[pkg] = version(pkg)
    except Exception:       # a package missing is recorded as missing, not fatal
        pass
    return out


def write(out_dir: Path, step: str, inputs: dict[str, Path] | None = None, seeds: dict | None = None,
          settings: dict | None = None, extra: dict | None = None,
          known: dict[str, str] | None = None) -> Path:
    """The manifest of ``out_dir``: written last, after every output, so its output hashes are final.
    ``known`` (relative name -> SHA-256) saves re-reading an output that was hashed as it was written."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    known = known or {}
    outputs = {str(p.relative_to(out_dir)): (known.get(str(p.relative_to(out_dir))) or sha256(p))
               for p in sorted(out_dir.rglob("*")) if p.is_file() and p.name != NAME}
    doc = {
        "step": step,
        "command": " ".join([Path(sys.executable).name, "-m", *sys.argv]) if sys.argv else "",
        "date": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "study": commit(),
        "tools": tools(),
        "seeds": seeds or {},
        "settings": settings or {},
        "inputs": {k: tree_hash(v) for k, v in (inputs or {}).items() if Path(v).exists()},
        "outputs": outputs,
        **(extra or {}),
    }
    path = out_dir / NAME
    path.write_text(json.dumps(doc, indent=1, default=str) + "\n")
    return path


def read(out_dir: Path) -> dict | None:
    p = Path(out_dir) / NAME
    return json.loads(p.read_text()) if p.exists() else None


if __name__ == "__main__":       # python -m placement_choice.manifest DIR STEP: a manifest for a directory a script filled
    write(Path(sys.argv[1]), sys.argv[2])
