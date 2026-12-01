"""Problem relevance (PLAN.md §3, D5, decided 29 November 2026: an LLM judge, blind to the code).

For each problem of a stream, a model reads only the problem's spec (the text the agent was given)
and a list of class names (names only, no code), and names the classes the spec names or implies.
Class names come from the data sets measured on the stream (through the lock: a confirmatory data
set's names are not read before the registration).

The judge is Claude Code run headless (``claude -p``) on the author's subscription, authenticated by
``CLAUDE_CODE_OAUTH_TOKEN`` (made with ``claude setup-token``) from the environment. It stays blind to
the code: every call runs in a fresh empty folder, with no tools, no MCP servers, no settings, hooks
or CLAUDE.md, and no saved session; the judge's instructions replace Claude Code's system prompt.
ANTHROPIC_API_KEY is removed from the call's environment so the subscription token is what is used.

Each judgement is cached by the hash of its prompt and settings in ``judgements.jsonl``, so a rerun
costs nothing and the same prompt always gives the recorded answer. ``relevance.json`` (problem id ->
relevant class names) is what the model reads.

    python -m placement_choice.relevance --dataset NAME [NAME ...]
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from .progress import Progress
from . import manifest, paths, registry, stream

PROMPT_VERSION = 1
ROUTE = "claude -p"
TOKEN = "CLAUDE_CODE_OAUTH_TOKEN"
CALL_TIMEOUT = 600   # seconds for one judgement
SYSTEM = (
    "You judge which classes of a Java codebase a software requirement concerns. You see only the "
    "requirement and the class names, never the code. A class is relevant when the requirement names "
    "the concept the class is named for, or clearly implies it (the entity it changes, the endpoint it "
    "is served by, the rule it states). Do not guess from generic names (Util, Helper, Config) unless "
    "the requirement implies them. Answer with JSON only: {\"relevant\": [\"ClassName\", ...]}, using "
    "names exactly as given; an empty list when none is relevant.")


def class_names(reg: dict, datasets: list[str]) -> list[str]:
    names = set()
    for name in datasets:
        registry.dataset(reg, name)          # the lock
        for f in (paths.RESULTS / "measure" / name).glob("*/classes.csv"):
            with f.open() as fh:
                names |= {r["type"].split(".")[-1] for r in csv.DictReader(fh)}
    return sorted(names)


def prompt(spec: str, names: list[str]) -> str:
    return f"Requirement:\n{spec}\n\nClass names:\n" + "\n".join(names)


def claude_exe() -> str:
    exe = shutil.which("claude")
    if not exe:
        raise SystemExit("relevance: `claude` (Claude Code) is not on the PATH")
    return exe


def environment() -> dict:
    """The call's environment: the subscription token, never an API key (which would take precedence)."""
    if not os.environ.get(TOKEN):
        raise SystemExit(f"relevance: set {TOKEN} (make one with `claude setup-token`), e.g.\n"
                         f"  export {TOKEN}=sk-ant-oat01-...")
    env = {k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")}
    return env


def command(exe: str, model: str, effort: str) -> list[str]:
    """Headless Claude Code, blind to the code: no tools, MCP servers, settings or saved session."""
    return [exe, "-p", "--model", model, "--effort", effort, "--system-prompt", SYSTEM,
            "--tools", "", "--strict-mcp-config", "--setting-sources", "",
            "--no-session-persistence", "--output-format", "json"]


def parse_answer(raw: str) -> list[str]:
    start, end = raw.find("{"), raw.rfind("}")
    doc = json.loads(raw[start:end + 1]) if start >= 0 else {"relevant": []}
    return list(doc.get("relevant") or [])


def judge(exe: str, model: str, effort: str, text: str, env: dict) -> dict:
    with tempfile.TemporaryDirectory(prefix="relevance-judge-") as empty:
        proc = subprocess.run(command(exe, model, effort), input=text, capture_output=True, text=True,
                              cwd=empty, env=env, timeout=CALL_TIMEOUT)
    try:
        out = json.loads(proc.stdout)
    except json.JSONDecodeError:
        raise SystemExit(f"relevance: claude -p failed (exit {proc.returncode}):\n{proc.stderr or proc.stdout}")
    if proc.returncode != 0 or out.get("is_error"):
        raise SystemExit(f"relevance: claude -p failed (exit {proc.returncode}, {out.get('subtype')}): "
                         f"{out.get('result') or proc.stderr}")
    used = sorted((out.get("modelUsage") or {}).keys())
    record = {"model": ",".join(used) or model, "session_id": out.get("session_id"),
              "cost_usd": out.get("total_cost_usd")}
    if out.get("stop_reason") == "refusal":
        return {"relevant": [], "refusal": True, **record}
    return {"relevant": parse_answer(out.get("result") or ""), **record}


def claude_version(exe: str) -> str:
    return subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=60).stdout.strip()


def run(datasets: list[str]) -> Path:
    reg = registry.load()
    streams = {registry.dataset(reg, d).get("stream") for d in datasets}
    if len(streams) != 1 or None in streams:
        raise SystemExit("relevance: name chain data sets of one stream (histories have no spec to judge)")
    sname = streams.pop()
    cfg = reg.get("relevance") or {}
    model, effort = cfg.get("model", "claude-opus-5-5"), cfg.get("effort", "medium")
    exe, env = claude_exe(), environment()
    version = claude_version(exe)
    out = paths.RESULTS / "relevance" / sname
    out.mkdir(parents=True, exist_ok=True)
    cache_file = out / "judgements.jsonl"
    cache = {}
    if cache_file.exists():
        for line in cache_file.read_text().splitlines():
            r = json.loads(line)
            cache[r["key"]] = r
    names = class_names(reg, datasets)
    problems = stream.load(reg, sname)
    relevance = {}
    prog = Progress(f"relevance {sname}", total=len(problems), unit="problems", every=0)
    with cache_file.open("a") as fh:
        for cp, p in sorted(problems.items()):
            text = prompt(p["spec"], names)
            key = hashlib.sha256(f"{PROMPT_VERSION}\n{ROUTE}\n{model}\n{effort}\n{SYSTEM}\n{text}".encode()).hexdigest()
            if key not in cache:
                r = {"key": key, "problem": p["id"], "cp": cp, **judge(exe, model, effort, text, env)}
                fh.write(json.dumps(r) + "\n")
                fh.flush()
                cache[key] = r
                prog.step(note=f"cp{cp} {p['id']}: {', '.join(r['relevant']) or '(none)'}")
            else:
                prog.step(note=f"cp{cp} {p['id']}: cached")
            relevance[p["id"]] = [n for n in cache[key]["relevant"] if n in names]
    prog.done()
    (out / "relevance.json").write_text(json.dumps(relevance, indent=1) + "\n")
    (out / "classes.txt").write_text("\n".join(names) + "\n")
    manifest.write(out, "relevance judge", settings={"route": ROUTE, "claude_code": version, "model": model,
                                                     "effort": effort, "prompt_version": PROMPT_VERSION,
                                                     "datasets": datasets, "system": SYSTEM,
                                                     "judge_command": command("claude", model, effort)})
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", nargs="+", required=True)
    a = ap.parse_args()
    print(run(a.dataset))


if __name__ == "__main__":
    main()
