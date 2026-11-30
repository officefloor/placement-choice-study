"""Problem relevance (PLAN.md §3, D5, decided 29 November 2026: an LLM judge, blind to the code).

For each problem of a stream, a model reads only the problem's spec (the text the agent was given)
and a list of class names (names only, no code), and names the classes the spec names or implies.
Class names come from the data sets measured on the stream (through the lock: a confirmatory data
set's names are not read before the registration).

Each judgement is cached by the hash of its prompt in ``judgements.jsonl``, so a rerun costs nothing
and the same prompt always gives the recorded answer. ``relevance.json`` (problem id -> relevant
class names) is what the model reads.

    python -m placement_choice.relevance --dataset NAME [NAME ...]

Needs Anthropic credentials (ANTHROPIC_API_KEY, or `ant auth login`).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path

from .progress import Progress
from . import manifest, paths, registry, stream

PROMPT_VERSION = 1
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


def judge(client, model: str, max_tokens: int, text: str) -> dict:
    response = client.beta.messages.create(
        model=model, max_tokens=max_tokens, system=SYSTEM,
        output_config={"effort": "medium"},
        betas=["server-side-fallback-2026-07-01"], fallbacks="default",
        messages=[{"role": "user", "content": text}])
    if response.stop_reason == "refusal":
        return {"relevant": [], "refusal": True, "model": response.model}
    raw = "".join(b.text for b in response.content if b.type == "text").strip()
    start, end = raw.find("{"), raw.rfind("}")
    doc = json.loads(raw[start:end + 1]) if start >= 0 else {"relevant": []}
    return {"relevant": list(doc.get("relevant") or []), "model": response.model, "request_id": response._request_id}


def run(datasets: list[str]) -> Path:
    import anthropic
    reg = registry.load()
    streams = {registry.dataset(reg, d).get("stream") for d in datasets}
    if len(streams) != 1 or None in streams:
        raise SystemExit("relevance: name chain data sets of one stream (histories have no spec to judge)")
    sname = streams.pop()
    cfg = reg.get("relevance") or {}
    model, max_tokens = cfg.get("model", "claude-opus-5-5"), int(cfg.get("max_tokens", 2000))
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
    client = anthropic.Anthropic()
    relevance = {}
    prog = Progress(f"relevance {sname}", total=len(problems), unit="problems", every=0)
    with cache_file.open("a") as fh:
        for cp, p in sorted(problems.items()):
            text = prompt(p["spec"], names)
            key = hashlib.sha256(f"{PROMPT_VERSION}\n{model}\n{SYSTEM}\n{text}".encode()).hexdigest()
            if key not in cache:
                r = {"key": key, "problem": p["id"], "cp": cp, **judge(client, model, max_tokens, text)}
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
    manifest.write(out, "relevance judge", settings={"model": model, "prompt_version": PROMPT_VERSION,
                                                     "datasets": datasets, "system": SYSTEM})
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", nargs="+", required=True)
    a = ap.parse_args()
    print(run(a.dataset))


if __name__ == "__main__":
    main()
