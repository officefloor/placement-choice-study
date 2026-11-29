"""A problem stream, read at its pinned ref: per checkpoint (1-based) its id, kind (`type`: additive
or mutative), the checkpoints it mutates (`mutates`) and its spec (the text the agent was given)."""

from __future__ import annotations

import yaml

from . import gitio


def parse(text: str) -> dict[int, dict]:
    doc = yaml.safe_load(text)
    return {i: {"id": c["id"], "type": c.get("type", "additive"),
                "mutates": [int(m) for m in (c.get("mutates") or [])],
                "spec": " ".join(str(c.get("spec") or "").split())}
            for i, c in enumerate(doc["checkpoints"], start=1)}


def load(reg: dict, name: str) -> dict[int, dict]:
    s = reg["streams"][name]
    if s.get("remote"):
        gitio.ensure_at(s["repo"], s["remote"], s["ref"])
    return parse(gitio.show(s["repo"], s["ref"], s["checkpoints"]))
