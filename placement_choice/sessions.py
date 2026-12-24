"""What the agent read before it first edited (PLAN.md §11 row 31, reading c: salience).

Each agent chain keeps one session per checkpoint, committed on its branch as
``evolve-results/capture/cpNN.agent.jsonl``. They are read from git at the chain's pinned head (``git
show``, no checkout). Open-source histories have none: reading c is then not available.

**The rule, as implemented.** A Java source file is **read** at a checkpoint when the session printed
its content before the session's first edit of any file. Tool calls of subagents count with the rest.

- Printed: the ``Read`` tool (``file_path``); the ``Grep`` tool with ``output_mode`` ``content`` on a
  named file (``path``); and, in a ``Bash`` command, ``cat``, ``nl``, ``bat``, ``more``, ``less``, ``head``,
  ``tail``, ``sed`` (without ``-i``), ``awk``, and ``grep``/``egrep``/``fgrep``/``rg`` printing content (not
  ``-l``, ``-L``, ``-c``, ``-q`` and their long forms), each on the files it names. A command's pattern or
  program and the values of its options are not files.
- Not printed: commands that only name or list files (``grep -l``, ``find``, ``ls``, ``wc``, ``git
  status``, and any other command); a ``grep -r`` on a directory (which files it printed from is not
  read here); an argument holding a glob (``*``, ``?``, ``[``), which is skipped, as which files it
  matched is not known; text arriving on a pipe.
- A command line is split on newlines, and on ``;``, ``&&``, ``||``, ``|`` and ``&`` outside quotes
  (heredoc bodies dropped first); each part is read on its own (``xargs``'s files arrive on a pipe). ``cd`` moves the working directory for the rest of the session, and
  relative paths resolve against it. The repository's root is the session's first ``cwd`` (its init
  record); paths outside it, and files that are not ``.java``, are not kept.
- **The first edit**: an ``Edit``, ``MultiEdit``, ``Write`` or ``NotebookEdit`` call, or a ``Bash`` part
  that writes inside the repository: ``sed -i``, ``perl -i``, ``tee``, ``cp``, ``mv``, ``rm``, ``patch``,
  ``git apply``/``checkout``/``restore``, or an output redirection (``>``, ``>>``) to a path in it (not
  ``/dev/null``, not a file outside the root such as ``/tmp``). Reads from that call on are not counted.

A session is **parsed** when its init record gives the root; lines that are not JSON are counted and
skipped. The bound the row states: an agent reads a class because it means to change it as well as
before choosing it, so what was read before the first edit bounds the pull of looking; it does not
separate it from the choice.

    python -m placement_choice.sessions --dataset NAME [--out DIR]
"""

from __future__ import annotations

import argparse
import csv
import json
import posixpath
import re
import shlex
from dataclasses import dataclass, field
from pathlib import Path

from . import chains, gitio, paths, registry

CAPTURE = "evolve-results/capture/cp{n:02d}.agent.jsonl"
EDIT_TOOLS = {"Edit", "MultiEdit", "Write", "NotebookEdit"}
PRINTERS = {"cat", "nl", "bat", "more", "less", "head", "tail", "sed", "awk", "gawk", "grep", "egrep", "fgrep", "rg"}
GREP = {"grep", "egrep", "fgrep", "rg"}
QUIET_GREP = {"-l", "-L", "-c", "-q", "--files-with-matches", "--files-without-match", "--count", "--quiet",
              "--silent", "-s"}
#: options whose value is the next word, per command (a value attached, -n20, is one word)
VALUED = {"grep": {"-e", "-f", "-A", "-B", "-C", "-m", "--max-count", "--include", "--exclude", "--exclude-dir"},
          "rg": {"-e", "-f", "-A", "-B", "-C", "-m", "-g", "--glob", "-t", "--type", "-T"},
          "sed": {"-e", "-f", "-l"}, "awk": {"-F", "-v", "-f"}, "gawk": {"-F", "-v", "-f"},
          "head": {"-n", "-c"}, "tail": {"-n", "-c"}, "less": {"-x", "-p"}, "nl": {"-b", "-w", "-s", "-v", "-i"}}
WRITERS = {"tee", "cp", "mv", "rm", "patch"}
HEREDOC = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")
GLOB = re.compile(r"[*?\[]")


@dataclass
class Session:
    parsed: bool = False
    root: str | None = None
    read: set[str] = field(default_factory=set)          # repo-relative .java paths printed before the first edit
    edited: bool = False
    tool_uses: int = 0
    globs_skipped: int = 0
    bad_lines: int = 0


def _strip_heredocs(cmd: str) -> str:
    out, lines, i = [], cmd.split("\n"), 0
    while i < len(lines):
        line = lines[i]
        out.append(line)
        m = HEREDOC.search(line)
        i += 1
        if m:
            end = m.group(2)
            while i < len(lines) and lines[i].strip() != end:
                i += 1
            i += 1
    return "\n".join(out)


SEPARATORS = {";", "&&", "||", "|", "&", "|&", ";;"}


def _parts(cmd: str) -> list[list[str]]:
    """The command line's parts as words, quote-aware within a line: split on newlines and on ``;``,
    ``&&``, ``||``, ``|`` and ``&`` outside quotes; redirection operators kept as words of their own."""
    out: list[list[str]] = []
    for line in cmd.split("\n"):
        lex = shlex.shlex(line, posix=True, punctuation_chars=True)
        lex.whitespace_split = True
        lex.commenters = ""
        try:
            toks = list(lex)
        except ValueError:                        # an unbalanced quote: words as the spaces part them
            toks = line.split()
        cur: list[str] = []
        for t in toks:
            if t in SEPARATORS:
                if cur:
                    out.append(cur)
                cur = []
            else:
                cur.append(t)
        if cur:
            out.append(cur)
    return out


class _Reader:
    def __init__(self, root: str):
        self.root = posixpath.normpath(root)
        self.cwd = self.root
        self.s = Session(parsed=True, root=self.root)

    def rel(self, p: str) -> str | None:
        """A path as the repository names it, or None outside the root."""
        if not p:
            return None
        full = posixpath.normpath(p if p.startswith("/") else posixpath.join(self.cwd, p))
        if full == self.root or not full.startswith(self.root + "/"):
            return None
        return full[len(self.root) + 1:]

    def keep(self, p: str) -> None:
        if GLOB.search(p):
            self.s.globs_skipped += 1
            return
        r = self.rel(p)
        if r is not None and r.endswith(".java"):
            self.s.read.add(r)

    def writes_inside(self, words: list[str]) -> bool:
        return any(self.rel(w) is not None for w in words if not w.startswith("-"))

    def bash(self, command: str) -> None:
        """Each part of a command line; stops at the first part that edits."""
        for part in _parts(_strip_heredocs(command)):
            if self.s.edited:
                return
            w: list[str] = []
            i = 0
            while i < len(part):
                t = part[i]
                if t in (">", ">>", "&>", ">|", "&>>"):
                    tgt = part[i + 1] if i + 1 < len(part) else ""
                    if w and re.fullmatch(r"\d", w[-1]):
                        w.pop()                          # 2> file: the descriptor, not a word
                    if tgt and not tgt.startswith("/dev/") and self.rel(tgt) is not None:
                        self.s.edited = True             # output into the repository
                        return
                    i += 2
                    continue
                if t in (">&", "<&"):
                    if w and re.fullmatch(r"\d", w[-1]):
                        w.pop()
                    i += 2
                    continue
                if t in ("<", "<<", "<<<", "(", ")", "{", "}"):
                    i += 2 if t in ("<", "<<<") else 1
                    continue
                w.append(t)
                i += 1
            while w and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*=.*", w[0]):   # VAR=value cmd
                w = w[1:]
            while w and w[0] in ("sudo", "command", "time", "nohup", "xargs"):
                w = w[1:] if w[0] != "xargs" else []     # xargs: its files arrive on a pipe
            if not w:
                continue
            cmd = posixpath.basename(w[0])
            args = w[1:]
            if cmd == "cd":
                target = args[0] if args else self.root
                if not GLOB.search(target) and target != "-":
                    self.cwd = posixpath.normpath(target if target.startswith("/") else posixpath.join(self.cwd, target))
                continue
            if cmd == "sed" and any(a == "-i" or a.startswith("-i") or a.startswith("--in-place") for a in args):
                if self.writes_inside(args):
                    self.s.edited = True
                    return
                continue
            if cmd == "perl" and any(re.fullmatch(r"-\w*i\S*", a) for a in args):
                self.s.edited = True
                return
            if cmd in WRITERS and self.writes_inside(args):
                self.s.edited = True
                return
            if cmd == "git" and args[:1] and args[0] in ("apply", "checkout", "restore"):
                self.s.edited = True
                return
            if cmd in PRINTERS:
                self.printed(cmd, args)

    def printed(self, cmd: str, args: list[str]) -> None:
        valued = VALUED.get(cmd, set())
        files, program_needed, i = [], cmd in ("sed", "awk", "gawk") or cmd in GREP, 0
        if cmd in GREP and any(a in QUIET_GREP or (a.startswith("-") and not a.startswith("--") and
                                                   set(a[1:]) & set("lLcq")) for a in args):
            return
        given_program = False
        while i < len(args):
            a = args[i]
            if a == "--":
                files += args[i + 1:]
                break
            if a.startswith("-") and len(a) > 1:
                name = a.split("=", 1)[0]
                if name in valued and "=" not in a and (len(a) == 2 or name == a):
                    if name in ("-e", "-f"):
                        given_program = True
                    i += 2
                    continue
                if cmd in ("head", "tail") and re.fullmatch(r"-\d+", a):
                    i += 1
                    continue
                i += 1
                continue
            if program_needed and not given_program:
                given_program = True                 # the pattern, the sed script or the awk program
                i += 1
                continue
            files.append(a)
            i += 1
        for f in files:
            self.keep(f)

    def tool(self, name: str, inp: dict) -> None:
        if self.s.edited:
            return
        self.s.tool_uses += 1
        if name in EDIT_TOOLS:
            self.s.edited = True
        elif name == "Read":
            self.keep(str(inp.get("file_path") or ""))
        elif name == "Grep" and inp.get("output_mode") == "content" and inp.get("path"):
            p = str(inp["path"])
            if p.endswith(".java"):
                self.keep(p)
        elif name == "Bash":
            self.bash(str(inp.get("command") or ""))


def parse(lines) -> Session:
    """One session's jsonl, defensively: records that are not JSON are counted and skipped; tool calls
    are the ``tool_use`` blocks of assistant messages, in order."""
    reader: _Reader | None = None
    bad = 0
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            r = json.loads(line)
        except ValueError:
            bad += 1
            continue
        if not isinstance(r, dict):
            continue
        if reader is None:
            if r.get("type") == "system" and r.get("cwd"):
                reader = _Reader(str(r["cwd"]))
            continue
        if r.get("type") != "assistant":
            continue
        content = (r.get("message") or {}).get("content")
        for b in content if isinstance(content, list) else []:
            if isinstance(b, dict) and b.get("type") == "tool_use" and isinstance(b.get("input"), dict):
                reader.tool(str(b.get("name") or ""), b["input"])
    s = reader.s if reader is not None else Session()
    s.bad_lines = bad
    return s


def chain_sessions(repo: Path, sha: str, cps: list[int]) -> dict[int, Session | None]:
    """Each checkpoint's session at the chain's head; None where none was kept."""
    out: dict[int, Session | None] = {}
    for n in cps:
        try:
            text = gitio.show(repo, sha, CAPTURE.format(n=n))
        except Exception:                    # noqa: BLE001 - no session kept for this checkpoint
            out[n] = None
            continue
        out[n] = parse(text.splitlines()) if text else None
    return out


def write_chain(d: Path, sessions: dict[int, Session | None]) -> dict:
    """``reads.csv`` (cp, path) and ``sessions.json`` (per checkpoint: found, parsed) in a chain's
    measured directory; data.load_cluster reads them beside the tables."""
    d.mkdir(parents=True, exist_ok=True)
    with (d / "reads.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["cp", "path"])
        for n, s in sorted(sessions.items()):
            for p in sorted(s.read if s else ()):
                w.writerow([n, p])
    per = {str(n): {"found": s is not None, "parsed": bool(s and s.parsed), "edited": bool(s and s.edited),
                    "read": len(s.read) if s else 0, "globs_skipped": s.globs_skipped if s else 0,
                    "bad_lines": s.bad_lines if s else 0} for n, s in sorted(sessions.items())}
    (d / "sessions.json").write_text(json.dumps(per, indent=1) + "\n")
    return coverage(per)


def coverage(per: dict) -> dict:
    n = len(per)
    return {"checkpoints": n, "found": sum(v["found"] for v in per.values()),
            "parsed": sum(v["parsed"] for v in per.values()),
            "with reads": sum(v["read"] > 0 for v in per.values()),
            "share parsed": sum(v["parsed"] for v in per.values()) / n if n else None}


def dataset(name: str, out: Path | None = None) -> dict:
    """Every chain of a data set (through the lock): its sessions read and written beside its tables."""
    reg = registry.load()
    ds = registry.dataset(reg, name)
    if ds["kind"] != "chains":
        return {"note": "not available: a history keeps no agent sessions"}
    out = out or paths.RESULTS / "measure"
    repos = reg["repos"]
    res: dict[str, dict] = {}
    for h in chains.read_heads():
        if h["dataset"] != name:
            continue
        repo = Path(repos[h["repo"]]["path"]).expanduser()
        d = out / name / Path(str(_chain_dir(h))).name
        units = d / "units.csv"
        cps = sorted({int(r["cp"]) for r in csv.DictReader(units.open())}) if units.exists() else \
            list(range(1, 251))
        cov = write_chain(d, {n: s for n, s in chain_sessions(repo, h["sha"], cps).items()
                              if units.exists() or s is not None})
        res.setdefault(h["arm"], []).append(cov)
    return {a: {k: sum(c[k] for c in cs) for k in ("checkpoints", "found", "parsed", "with reads")}
            for a, cs in res.items()}


def _chain_dir(h: dict) -> Path:
    from .measure import chain_dir
    return chain_dir(h)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--dataset", required=True)
    ap.add_argument("--out", type=Path, help="where the chains' directories are (default results/measure)")
    a = ap.parse_args()
    print(json.dumps(dataset(a.dataset, a.out), indent=1))


if __name__ == "__main__":
    main()
