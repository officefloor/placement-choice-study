"""The ICSA paper: how often the cost gate acted (called by paperICSA.tables).

Two analyses scored each change by a structural cost and could act on the score. In one the
agent's prompt held the cost formula, and a change over the line was discarded, a refactoring run,
and the change tried again. In the other the prompt was the plain request, and a change over the
line had one refactoring and one more try, which was then kept whatever it scored. A reader of the
first cannot tell what the prompt did from what the gate did without knowing how often the gate
acted. This table counts it, in both styles, from what the harness recorded beside each change.

Per analysis and style, over the pinned chains (pins/heads.tsv): each change's record
(``evolve-results/capture/cp<n>.json`` at the chain's head) holds ``impact_gate``: the line (a
percentile of a reference distribution of costs), the tries (``attempts``, each an ``implement``
or a ``refactor``, an implement with its ``grade``, the percentile its cost fell at), and whether
the chain was stopped. A change is *over the line* when a try's grade is at or above the line.
Whether the prompt held the formula is read from the prompt recorded with the change
(``request.prompt`` names ``WMC_other``), not from the analysis's name. A chain whose first change
has no gate is not read further.
"""

from __future__ import annotations

import json
from pathlib import Path

from placement_choice import chains, gitio, registry
from placement_choice.paper import Paper
from placement_choice.progress import Progress

ARMS = {"spring": "Spring", "officefloor": "OfficeFloor"}
CAPTURE = "evolve-results/capture"
FORMULA_WORD = "WMC_other"


def tally(records: list[dict]) -> dict:
    """Counts over one chain's change records (each a parsed cp<n>.json); changes without a gate
    are left out."""
    t = {"changes": 0, "over_first": 0, "refactors": 0, "over_kept": 0, "stopped": 0, "formula": 0,
         "lines": set(), "budgets": set(), "modes": set()}
    for d in records:
        g = d.get("impact_gate") or {}
        if not g.get("enabled"):
            continue
        tries = [a for a in g.get("attempts") or [] if a.get("kind") == "implement"]
        line = g.get("block_percentile")
        t["changes"] += 1
        t["over_first"] += bool(tries and tries[0].get("grade", 0) >= line)
        t["over_kept"] += bool(tries and tries[-1].get("grade", 0) >= line)
        t["refactors"] += int(g.get("refactors") or 0)
        t["stopped"] += bool(g.get("stopped"))
        t["formula"] += FORMULA_WORD in ((d.get("request") or {}).get("prompt") or "")
        t["lines"].add(line)
        t["budgets"].add(g.get("max_refactors"))
        t["modes"].add(g.get("enforcement") or "block")
    return t


def records(repo: Path, head: str) -> list[dict]:
    """The chain's change records at its head, or none if its first change has no gate."""
    files = sorted(f for f in gitio.ls(repo, head, CAPTURE)
                   if f.endswith(".json") and Path(f).name.startswith("cp"))
    out = []
    for i, f in enumerate(files):
        d = json.loads(gitio.show(repo, head, f))
        if i == 0 and not (d.get("impact_gate") or {}).get("enabled"):
            return []
        out.append(d)
    return out


def _set(values: set) -> str:
    return ", ".join(str(v) for v in sorted(values, key=str)) or "–"


def build(p: Paper, short=lambda n: n) -> None:
    reg = registry.load()
    todo = []
    for n in p.datasets:
        registry.dataset(reg, n)  # the lock, as everywhere
        todo += [(n, h) for h in chains.read_heads() if h["dataset"] == n and h["arm"] in ARMS]
    prog = Progress(f"{p.label()} cost gate", total=len(todo), unit="chains")
    per: dict[tuple, list[dict]] = {}
    by_chain = []
    for n, h in todo:
        repo = Path(reg["repos"][h["repo"]]["path"]).expanduser()
        t = tally(records(repo, h["sha"]))
        if t["changes"]:
            per.setdefault((n, h["arm"]), []).append(t)
            by_chain.append([short(n), ARMS[h["arm"]], h["chain"], t["changes"], t["over_first"],
                             t["refactors"], t["over_kept"], "yes" if t["stopped"] else "no"])
        prog.step(note=f"{short(n)} {h['arm']} chain{h['chain']}")
    prog.done()
    rows = []
    for n in p.datasets:
        for arm in ARMS:
            ts = per.get((n, arm))
            if not ts:
                continue
            changes = sum(t["changes"] for t in ts)
            over = sum(t["over_first"] for t in ts)
            told = sum(t["formula"] for t in ts)
            rows.append([short(n), ARMS[arm], len(ts),
                         "every change" if told == changes else "no change" if not told else f"{told} of {changes}",
                         _set(set().union(*(t["lines"] for t in ts))),
                         _set(set().union(*(t["modes"] for t in ts))),
                         _set(set().union(*(t["budgets"] for t in ts))),
                         changes, over, round(over / changes, 3),
                         f"{sum(1 for t in ts if t['over_first'])} of {len(ts)}",
                         sum(t["refactors"] for t in ts), sum(t["over_kept"] for t in ts),
                         sum(1 for t in ts if t["stopped"])])
    source = ("Source: each pinned chain's evolve-results/capture/cp<n>.json at its head (pins/heads.tsv), "
              "impact_gate and request.prompt (paperICSA/gate.py).")
    p.table("table8_gate", "Table 8. How often the cost gate acted (exploration)",
            ["Analysis", "Style", "Chains", "Formula in the prompt of", "Line (percentile)", "Mode",
             "Refactorings allowed", "Changes scored", "Over the line at the first try", "Share",
             "Chains with any", "Refactorings run", "Kept while over the line", "Chains stopped"], rows,
            "The analyses that scored each change by the structural cost. Formula in the prompt of: the "
            "changes whose recorded prompt states the cost formula (it names WMC_other). Line: the percentile "
            "of the reference distribution of costs at or above which a change is over the line (the reference "
            "is the cost of OfficeFloor's changes under a plain request, the same line for both styles: each "
            "chain's evolve-results/config/config.yaml, impact_gate). Mode: block, a change over the line is "
            "discarded, a refactoring is run on the code before it, and the change is tried again, up to the "
            "refactorings allowed, after which the chain stops; advisory, a change over the line has one "
            "refactoring and one more try, and that try is kept whatever it scores. Over the line at the first "
            "try: changes whose first try graded at or above the line. Chains with any: chains with at least "
            "one such change. Kept while over the line: changes whose last try still graded at or above the "
            "line. " + source)
    p.table("table8_gate_by_chain", "Table 8 by chain. How often the cost gate acted in each chain (exploration)",
            ["Analysis", "Style", "Chain", "Changes scored", "Over the line at the first try",
             "Refactorings run", "Kept while over the line", "Stopped"], by_chain,
            "Table 8's counts for each chain on its own. " + source)
