"""Phase 1: the exploration's numbers beside the pipeline's (PLAN.md §8.1: reproduce them through the
real pipeline, or explain each difference).

The exploration's outputs (``exploration/petclinic/*.txt``) are parsed, not rerun; the pipeline's are
read from ``results/model/<dataset>/``. Each row says what the exploration printed, what the pipeline
gives, and the difference. The known reasons a difference can have are listed in the report so the lab
note can name, for each row, which applies.

    python -m placement_choice.compare --dataset NAME [NAME ...]
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

from . import manifest, paths

EXPLORATION = paths.ROOT / "exploration" / "petclinic"
OUT = paths.RESULTS / "phase1"

#: What can make the pipeline differ from the exploration, by design.
REASONS = [
    ("set likelihood", "A unit choosing several existing classes is one set drawn without repeats (fitting.clogit); "
     "the exploration counted the classes chosen in the same checkpoint as rejected, which recovery showed biases "
     "every choice weight towards zero."),
    ("new-lines rule", "The pipeline's default is §3's finer rule (an insertion between an earlier problem's lines is "
     "an edit); the exploration used the plain rule (no line changed or removed). Both are in placements.csv."),
    ("class key", "Classes are keyed by package directory and name, following moves; the exploration used the simple "
     "name."),
    ("no handler", "Handlers are not read (§11 row 7): the choice model has no handler term, so the other weights "
     "are not conditional on it as the exploration's were."),
    ("sinew redefined", "Sinew is re-use beyond chance over a class's core members (cores.py); the exploration's "
     "'members' counted every member ever bound. Its weights and the horizon are on a different scale."),
    ("by line", "Home and mutative are read by line (the classes and units that edit existing lines), not by the "
     "stream's labels; the labelled home is in the extended choice fit beside the core."),
    ("measurement rerun", "Step 4 is rerun here on the same pinned heads with the copied instrument; the exploration "
     "read the predecessor's tables, partly rewritten by a stopped rerun."),
    ("lag", "Sinew is read one checkpoint before (D6), as the exploration did in effect."),
    ("terms", "The exploration's part 1 also carried shape stand-ins (methods, largest method, Gini, calls) beside "
     "the forces, so its weights are conditional on them; the pipeline's choice model holds the forces alone (shape "
     "is added in H9, shape_pull.json)."),
]


def _pct(s: str) -> float:
    return float(s.rstrip("%")) / 100


def parse_exploration() -> dict[tuple[str, str], dict]:
    out: dict[tuple[str, str], dict] = {}
    analysis = None
    for line in (EXPLORATION / "loop.txt").read_text().splitlines():
        if m := re.match(r"=== (\S+)", line):
            analysis = m.group(1)
        elif m := re.match(r"== (\w+): (\d+) new-line placements into existing classes, (\d+)% forced", line):
            arm = m.group(1)
            out.setdefault((analysis, arm), {}).update({"choices into existing": int(m.group(2)),
                                                        "forced share": int(m.group(3)) / 100})
        elif "part 1 (where)" in line and analysis:
            for k, v in re.findall(r"(\w+)=(-?[\d.]+)±", line):
                if k in ("mass", "volume", "home", "members"):
                    out[(analysis, arm)][f"choice {k}"] = float(v)
        elif "part 2 (forced)" in line and analysis:
            for k, v in re.findall(r"(\w+)=(-?[\d.]+)±", line):
                if k == "sinew":
                    out[(analysis, arm)]["forcing sinew"] = float(v)
        elif m := re.search(r"loop: sinew gained per forced placement ([\d.]+), per chosen placement ([\d.]+); half forced at sinew ([\d.]+)", line):
            out[(analysis, arm)].update({"gain forced": float(m.group(1)), "gain chosen": float(m.group(2)),
                                         "horizon": float(m.group(3))})
    for line in (EXPLORATION / "simfull.txt").read_text().splitlines():
        if m := re.match(r"== (\S+) (\w+)\s+\(birth rate additive (\d+)%, mutative (\d+)%\)", line):
            key = (m.group(1), m.group(2))
            out.setdefault(key, {}).update({"birth additive": int(m.group(3)) / 100, "birth mutative": int(m.group(4)) / 100})
        elif m := re.match(r"\s+observed\s+effective classes\s+([\d.]+)\s+top-3\s+(\d+)%\s+new classes\s+(\d+)%", line):
            out[key].update({"effective classes": float(m.group(1)), "top-3 share": int(m.group(2)) / 100,
                             "births": int(m.group(3)) / 100})
    for line in (EXPLORATION / "nl.txt").read_text().splitlines():
        if m := re.match(r"== (\S+) (\w+) mutative: .*into the mutated problem's home (\d+)%", line):
            out.setdefault((m.group(1), m.group(2)), {})["mutative into home"] = int(m.group(3)) / 100
    return out


def pipeline(name: str) -> dict[str, dict]:
    d = paths.RESULTS / "model" / name
    if not (d / "fits.json").exists():
        return {}
    fits = json.loads((d / "fits.json").read_text())
    point = json.loads((d / "point.json").read_text())
    sim = json.loads((d / "simulation.json").read_text()) if (d / "simulation.json").exists() else {}
    out = {}
    for arm, f in fits.items():
        terms = {t["term"]: t["estimate"] for t in (f.get("choice") or [])}
        forc = {t["term"]: t["estimate"] for t in (f.get("forcing") or [])}
        obs = (sim.get(arm) or {}).get("observed", {})
        out[arm] = {"birth additive": f["birth_rate"]["additive"], "birth mutative": f["birth_rate"]["mutative"],
                    "choice mass": terms.get("mass"), "choice volume": terms.get("size"),
                    "choice home": terms.get("home"),
                    "choice members": terms.get("sinew"), "forcing sinew": forc.get("sinew"),
                    "gain forced": f["loop"]["gain_forced"], "gain chosen": f["loop"]["gain_chosen"],
                    "horizon": f["horizon"], "effective classes": obs.get("effective"), "top-3 share": obs.get("top3"),
                    "births": obs.get("births"), "mutative into home": point.get(f"mutative into home [{arm}]")}
    return out


def run(names: list[str]) -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    ex = parse_exploration()
    rows = []
    for name in names:
        pl = pipeline(name)
        for arm in ("spring", "officefloor"):
            e = ex.get((name, arm), {})
            p = pl.get(arm, {})
            for k in sorted(set(e) | set(p)):
                ev, pv = e.get(k), p.get(k)
                diff = (pv - ev) if isinstance(ev, (int, float)) and isinstance(pv, (int, float)) else None
                rows.append({"dataset": name, "arm": arm, "measure": k, "exploration": ev, "pipeline": pv, "difference": diff})
    with (OUT / "comparison.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["dataset", "arm", "measure", "exploration", "pipeline", "difference"],
                           lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    fmt = lambda v: "–" if v is None else (f"{v:.2f}" if isinstance(v, float) else str(v))
    L = ["# Phase 1: the exploration beside the pipeline", "",
         "Generated by `python -m placement_choice.compare`. The exploration column is parsed from "
         "`exploration/petclinic/{loop,simfull,nl}.txt`; the pipeline column from `results/model/<dataset>/`. "
         "Choice weights are named as the exploration named them (volume = size, members = sinew).", "",
         "## Reasons a number can differ, by design", ""]
    L += [f"{i}. **{k}**: {v}" for i, (k, v) in enumerate(REASONS, 1)]
    for name in names:
        L += ["", f"## {name}", "", "| Arm | Measure | Exploration | Pipeline | Difference |", "|---|---|---|---|---|"]
        for r in rows:
            if r["dataset"] == name:
                L.append(f"| {r['arm']} | {r['measure']} | {fmt(r['exploration'])} | {fmt(r['pipeline'])} | {fmt(r['difference'])} |")
    (OUT / "COMPARISON.md").write_text("\n".join(L) + "\n")
    manifest.write(OUT, "phase 1 comparison", inputs={"exploration": EXPLORATION,
                                                      **{n: paths.RESULTS / "model" / n for n in names}})
    return OUT


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", nargs="+", required=True)
    print(run(ap.parse_args().dataset))


if __name__ == "__main__":
    main()
