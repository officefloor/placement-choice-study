"""Synthetic chains from known forces (PLAN.md §8.1, phase 0: parameter recovery).

Each synthetic chain is written as the measurement step writes a real one (units.csv,
placements.csv, classes.csv, sinew.csv), so recovery tests the whole path from the tables to the
fitted forces, not the fitting alone. The process is the model's own:

- each checkpoint brings 1 + Poisson(``choices``) class choices; every fourth checkpoint from the
  eighth is mutative and mutates two earlier ones
- birth: logistic(birth · [1, mutative, stage])
- choice among the existing classes not yet taken at the checkpoint: conditional logit on
  log(1 + mass), log(1 + size), handler, log(1 + home), log(1 + sinew one checkpoint before)
- forced: logistic(forcing · [1, log(1 + sinew), log(1 + mass), log(1 + size), mutative, stage])
- sinew gained: Poisson(gain_forced) or Poisson(gain_chosen); size grows by the lines placed
- one edit in five checkpoints touches a random class (not new lines: tests that edits are set apart)
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from ..measure import CLASS_FIELDS, PLACEMENT_FIELDS, sinew_rows, write_csv


@dataclass
class Truth:
    birth: dict = field(default_factory=lambda: {"one": -1.0, "mutative": -0.5, "stage": -1.0})
    choice: dict = field(default_factory=lambda: {"mass": 1.5, "size": 0.5, "handler": 0.8, "home": 0.7, "sinew": -0.3})
    forcing: dict = field(default_factory=lambda: {"one": -2.0, "sinew": 1.0, "mass": -0.3, "size": 0.0,
                                                   "mutative": 0.3, "stage": 0.5})
    gain_forced: float = 1.0
    gain_chosen: float = 0.1
    start_classes: int = 25
    handlers: int = 2
    checkpoints: int = 60
    choices: float = 1.5


def _logistic(z: float) -> float:
    return 1 / (1 + math.exp(-z))


def chain(t: Truth, rng: np.random.Generator, out: Path) -> None:
    classes = {f"pkg/C{i}": {"size": float(rng.integers(5, 80)), "handler": i < t.handlers, "mass": 0, "members": []}
               for i in range(t.start_classes)}
    sinew_after: dict[str, list[tuple[int, int]]] = {}
    placements, class_rows, units = [], [], []
    placed_by: dict[int, dict[str, int]] = {}
    nb = 0
    member_n = 0
    for cp in range(1, t.checkpoints + 1):
        mutative = cp >= 8 and cp % 4 == 0
        mutates = sorted(rng.choice(np.arange(1, cp), 2, replace=False).tolist()) if mutative else []
        stage = cp / t.checkpoints
        for k, c in classes.items():
            class_rows.append({"cp_from": cp, "cp_to": cp, "cls": k, "path": k + ".java", "type": k.split("/")[-1],
                               "methods": 1, "size": c["size"], "handler": c["handler"],
                               # encapsulation and link weight for H10's code path: they grow with what is bound
                               "fields": len(c["members"]), "link_weight": 2 * c["mass"] + len(c["members"])})
        units.append({"cp": cp, "commit": f"c{cp}", "parent": f"c{cp - 1}", "label": f"p{cp}", "noop": False, "date": "",
                      "type": "mutative" if mutative else "additive", "mutates": " ".join(map(str, mutates)),
                      "problem": f"p{cp}", "endpoints": t.handlers,
                      "handlers": " ".join(k.split("/")[-1] for k, c in classes.items() if c["handler"])})
        home: dict[str, int] = {}
        for m in mutates:
            for k, n in placed_by.get(m, {}).items():
                home[k] = home.get(k, 0) + n

        def sinew_lag(k: str) -> int:
            v = 0
            for c_, s in sinew_after.get(k, []):
                if c_ <= cp - 1:
                    v = s
            return v

        taken: set[str] = set()
        rows_here = []
        for _ in range(1 + rng.poisson(t.choices)):
            b = t.birth
            if rng.random() < _logistic(b["one"] + b["mutative"] * mutative + b["stage"] * stage) or not (set(classes) - taken):
                nb += 1
                k = f"pkg/N{nb}"
                classes[k] = {"size": 0.0, "handler": False, "mass": 0, "members": []}
                born = True
            else:
                cand = sorted(set(classes) - taken)
                x = {"mass": [math.log1p(classes[n]["mass"]) for n in cand],
                     "size": [math.log1p(classes[n]["size"]) for n in cand],
                     "handler": [float(classes[n]["handler"]) for n in cand],
                     "home": [math.log1p(home.get(n, 0)) if mutative else 0.0 for n in cand],
                     "sinew": [math.log1p(sinew_lag(n)) for n in cand]}
                z = sum(t.choice[f] * np.array(x[f]) for f in t.choice)
                p = np.exp(z - z.max())
                k = cand[rng.choice(len(cand), p=p / p.sum())]
                born = False
            taken.add(k)
            c = classes[k]
            forced = False
            if not born:
                f = t.forcing
                z = (f["one"] + f["sinew"] * math.log1p(sinew_lag(k)) + f["mass"] * math.log1p(c["mass"])
                     + f["size"] * math.log1p(c["size"]) + f["mutative"] * mutative + f["stage"] * stage)
                forced = rng.random() < _logistic(z)
            gain = int(rng.poisson(t.gain_forced if forced else t.gain_chosen))
            new_members = [f"m{member_n + i}" for i in range(gain)]
            member_n += gain
            old = c["members"][:int(rng.integers(0, len(c["members"]) + 1))] if c["members"] else []
            c["members"] += new_members
            lines = int(3 + rng.poisson(5))
            rows_here.append(_row(cp, k, born, lines, forced, old + new_members, new=True))
        if cp % 5 == 0:
            k = sorted(classes)[int(rng.integers(len(classes)))]
            rows_here.append(_row(cp, k, False, 2, False, [], new=False))
        placements += rows_here
        for r in rows_here:
            c = classes[r["cls"]]
            if r["new_lines"]:
                c["mass"] += 1
            c["size"] += r["added"]
            placed_by.setdefault(cp, {})[r["cls"]] = placed_by.setdefault(cp, {}).get(r["cls"], 0) + 1
        # sinew after this checkpoint, the measurement's own way
        sinew_after = {}
        for s in sinew_rows(placements):
            sinew_after.setdefault(s["cls"], []).append((s["cp"], s["sinew"]))
    write_csv(out / "units.csv", units)
    write_csv(out / "placements.csv", placements, PLACEMENT_FIELDS)
    write_csv(out / "classes.csv", class_rows, CLASS_FIELDS)
    write_csv(out / "sinew.csv", sinew_rows(placements), ["cp", "cls", "sinew", "gained", "changes"])


def _row(cp, k, born, lines, forced, members, new: bool) -> dict:
    return {"cp": cp, "cls": k, "path": k + ".java", "type": k.split("/")[-1], "signature": f"m{cp}()",
            "host_new": born, "class_new": born, "injected": False, "pre_positions": 0, "added": lines, "moved": 0,
            "removed": 0, "edits": 0 if new else 1, "replacement": False, "placed": True, "intrudes": False,
            "new_lines_simple": new, "new_lines": new, "choice_class": 0 if forced else "", "forced": forced,
            "binding_method": 0, "binding_class": len(members), "members": " ".join(members)}


def dataset(root: Path, arms: dict[str, Truth], chains: int, seed: int) -> Path:
    """A synthetic data set: ``chains`` chains per arm under root/<arm>-chain<n>/."""
    rng = np.random.default_rng(seed)
    for arm, t in arms.items():
        for n in range(chains):
            chain(t, rng, root / f"{arm}-chain{n}")
    return root
