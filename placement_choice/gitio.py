"""Git, read-only, by subprocess."""

from __future__ import annotations

import codecs
import subprocess
from pathlib import Path

#: Paths as they are: by default git writes a path with non-ASCII characters (a Chinese folder name)
#: quoted and escaped ("src/\351\233\206..."), which no file has (17 December 2026: such files were
#: unreadable, and a commit touching only them was not counted as changing Java).
PLAIN = ["-c", "core.quotePath=false"]


def git(repo: Path, *args: str, check: bool = True) -> str:
    return subprocess.run(["git", *PLAIN, "-C", str(repo), *args], check=check, capture_output=True,
                          text=True, encoding="utf-8", errors="replace").stdout


def unquote(path: str) -> str:
    """A path git still quotes with core.quotePath off (one holding a quote, a backslash or a control
    character: C-style escapes, octal bytes of UTF-8) as the path it names."""
    if len(path) >= 2 and path[0] == '"' and path[-1] == '"':
        return codecs.escape_decode(path[1:-1].encode("utf-8"))[0].decode("utf-8", "replace")
    return path


def ok(repo: Path, *args: str) -> bool:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True).returncode == 0


def head(repo: Path) -> str:
    return git(repo, "rev-parse", "HEAD").strip()


def show(repo: Path, rev: str, path: str) -> str:
    return git(repo, "show", f"{rev}:{path}")


def ls(repo: Path, rev: str, root: str = "") -> list[str]:
    args = ["ls-tree", "-r", "--name-only", rev] + (["--", root] if root else [])
    return [unquote(l) for l in git(repo, *args).splitlines()]


def has_commit(repo: Path, rev: str) -> bool:
    return ok(repo, "cat-file", "-e", f"{rev}^{{commit}}")


def ensure_at(path: Path, remote: str, ref: str) -> None:
    """A clone of ``remote`` at ``path`` holding ``ref``: cloned where missing, fetched where it lacks
    the ref. Nothing is checked out; files are read at the ref."""
    path = Path(path).expanduser()
    if not (path / ".git").exists() and not (path / "HEAD").exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "clone", "--quiet", "--no-checkout", remote, str(path)], check=True)
    if not has_commit(path, ref):
        subprocess.run(["git", "-C", str(path), "fetch", "--quiet", "--tags", "origin"], check=True)
        if not has_commit(path, ref):
            subprocess.run(["git", "-C", str(path), "fetch", "--quiet", "origin", ref], check=True)


def materialise_many(repo: Path, rev: str, paths: list[str], dest: Path) -> None:
    """Files at rev written under dest, by one ``git cat-file --batch``."""
    if not paths:
        return
    req = "".join(f"{rev}:{p}\n" for p in paths).encode()
    out = subprocess.run(["git", *PLAIN, "-C", str(repo), "cat-file", "--batch"], input=req, check=True,
                         capture_output=True).stdout
    i = 0
    for p in paths:
        nl = out.index(b"\n", i)
        head_ = out[i:nl].split()
        if len(head_) < 3 or head_[1] == b"missing":
            i = nl + 1
            continue
        size = int(head_[2])
        f = dest / p
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(out[nl + 1:nl + 1 + size])
        i = nl + 1 + size + 1


def extract(repo: Path, rev: str, root: str, dest: Path) -> Path:
    """The files under root at rev, written under dest (empty where rev has none)."""
    dest.mkdir(parents=True, exist_ok=True)
    if ls(repo, rev, root):
        archive = subprocess.run(["git", *PLAIN, "-C", str(repo), "archive", rev] + ([root] if root else []),
                                 check=True, capture_output=True).stdout
        subprocess.run(["tar", "-x", "-C", str(dest)], input=archive, check=True)
    return dest
