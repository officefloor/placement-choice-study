"""Synthetic chains from known forces (PLAN.md §8.1, phase 0: parameter recovery).

Each synthetic chain is written as the measurement step writes a real one (units.csv,
placements.csv, classes.csv, sinew.csv), so recovery tests the whole path from the tables to the
fitted forces, not the fitting alone. The process is the model's own:

- each checkpoint first edits: from the eighth, every fourth checkpoint mutates two earlier ones and
  edits the classes their code went into; every fifth edits one class at random. Home is by line
  (the classes the checkpoint edits) and a checkpoint that edits is mutative, as the measurement reads
  them
- then 1 + Poisson(``choices``) class choices
- birth: logistic(birth · [1, mutative, stage])
- choice among the existing classes not yet taken at the checkpoint: conditional logit on
  log(1 + mass), log(1 + size), log(1 + home), log(1 + sinew one checkpoint before)
- forced: logistic(forcing · [1, log(1 + sinew), log(1 + mass), log(1 + size), mutative, stage] + the
  class's own leaning, ``trait_sd``: 0 unless the null of H3 is being simulated)
- the members bound: a forced choice adds Poisson(``gain_forced``) new members, a chosen one
  Poisson(``gain_chosen``); each also re-uses a run of the class's earlier members, from its first, so
  cores form. Sinew is read from them by the measurement's own code (cores.Tracker)
- size grows by the lines placed
- with ``convention`` (PLAN.md §11 row 31; off unless given, and then no draw is made for it, so the
  other synthetic data are unchanged): each class has a role (an annotation, or none) and methods of
  kinds; each checkpoint's new code has a kind; the choice adds the role's constant and kin · log(1 + the
  class's methods of that kind); the receiving class gains a method of the kind
- with ``convention["read"]`` (reading c): each checkpoint the agent reads each class's file with
  chance logistic(logit · [1, log(1 + mass)]); the choice adds read's weight; written as the session
  reader writes them (reads.csv, sessions.json)
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from ..cores import Tracker
from ..measure import CLASS_FIELDS, PLACEMENT_FIELDS, SINEW_FIELDS, write_csv


@dataclass
class Truth:
    birth: dict = field(default_factory=lambda: {"one": -1.0, "mutative": -0.5, "stage": -1.0})
    choice: dict = field(default_factory=lambda: {"mass": 1.5, "size": 0.5, "home": 0.7, "sinew": -0.3})
    forcing: dict = field(default_factory=lambda: {"one": -2.0, "sinew": 0.6, "mass": -0.3, "size": 0.0,
                                                   "mutative": 0.3, "stage": 0.5})
    gain_forced: float = 1.0
    gain_chosen: float = 0.1
    #: The null of H3 (PLAN.md §11 row 10): each class has a lasting leaning of its own to be forced
    #: (normal, this SD, on the logit), whatever its sinew. With ``forcing["sinew"]`` at 0, sinew and
    #: forcing still rise together across classes, with no force between them.
    trait_sd: float = 0.0
    #: Row 31's process: {"roles": {annotation or "": constant}, "role_p": [probabilities], "kin": weight,
    #: "kinds": [method annotations, "" for plain]}; None: no roles or kinds.
    convention: dict | None = None
    start_classes: int = 25
    checkpoints: int = 60
    choices: float = 1.5


def _logistic(z: float) -> float:
    return 1 / (1 + math.exp(-z))


def chain(t: Truth, rng: np.random.Generator, out: Path) -> None:
    trait = lambda: float(rng.normal(0, t.trait_sd)) if t.trait_sd else 0.0
    classes = {f"pkg/C{i}": {"size": float(rng.integers(5, 80)), "mass": 0, "members": [], "trait": trait()}
               for i in range(t.start_classes)}
    cv = t.convention
    roles = list(cv["roles"]) if cv else []

    def give_role(c: dict) -> None:
        if cv:
            c["role"] = roles[int(rng.choice(len(roles), p=cv.get("role_p")))]
            c["kinds"] = {}
            for _ in range(1 + int(rng.integers(3))):
                k = cv["kinds"][int(rng.integers(len(cv["kinds"])))]
                c["kinds"][k] = c["kinds"].get(k, 0) + 1
    for c in classes.values():
        give_role(c)
    rd = cv.get("read") if cv else None
    read_rows: list[dict] = []
    sessions: dict[str, dict] = {}
    tracker = Tracker()
    sinew_rows: list[dict] = []
    placements, class_rows, units = [], [], []
    placed_by: dict[int, dict[str, int]] = {}
    nb = 0
    member_n = 0
    for cp in range(1, t.checkpoints + 1):
        labelled = cp >= 8 and cp % 4 == 0
        mutates = sorted(rng.choice(np.arange(1, cp), 2, replace=False).tolist()) if labelled else []
        stage = cp / t.checkpoints
        for k, c in classes.items():
            class_rows.append({"cp_from": cp, "cp_to": cp, "cls": k, "path": k + ".java", "type": k.split("/")[-1],
                               "methods": 1, "size": c["size"], "cognitive": 1,
                               # encapsulation and link weight for H10's code path: they grow with what is bound
                               "fields": len(c["members"]), "link_weight": 2 * c["mass"] + len(c["members"]),
                               **({"decl": "class", "annotations": c["role"], "supers": "",
                                   "method_decls": ";".join(f"{k}|={n}" for k, n in sorted(c["kinds"].items()))}
                                  if cv else {})})
        units.append({"cp": cp, "commit": f"c{cp}", "parent": f"c{cp - 1}", "label": f"p{cp}", "noop": False, "date": "",
                      "type": "mutative" if labelled else "additive", "mutates": " ".join(map(str, mutates)),
                      "problem": f"p{cp}"})
        sinew_lag = dict(tracker.sinew)          # as it stood one checkpoint before
        # the edits first: home and mutative by line
        edits: dict[str, int] = {}
        for m in mutates:
            for k in placed_by.get(m, {}):
                edits[k] = edits.get(k, 0) + 1
        if cp % 5 == 0:
            k = sorted(classes)[int(rng.integers(len(classes)))]
            edits[k] = edits.get(k, 0) + 1
        mutative = bool(edits)
        rows_here = [_row(cp, k, False, 2, False, [], new=False) for k, n in sorted(edits.items()) for _ in range(n)]
        taken: set[str] = set()
        # one kind of new code per checkpoint: kin is read against the unit's kinds (data.load_cluster)
        kind = cv["kinds"][int(rng.integers(len(cv["kinds"])))] if cv else None
        seen: set[str] = set()
        if rd:
            a0, a1 = rd["logit"]
            seen = {k for k in sorted(classes) if rng.random() < _logistic(a0 + a1 * math.log1p(classes[k]["mass"]))}
            read_rows += [{"cp": cp, "path": k + ".java"} for k in sorted(seen)]
            sessions[str(cp)] = {"found": True, "parsed": True, "read": len(seen)}
        for _ in range(1 + rng.poisson(t.choices)):
            b = t.birth
            if rng.random() < _logistic(b["one"] + b["mutative"] * mutative + b["stage"] * stage) or not (set(classes) - taken):
                nb += 1
                k = f"pkg/N{nb}"
                classes[k] = {"size": 0.0, "mass": 0, "members": [], "trait": trait()}
                give_role(classes[k])
                born = True
            else:
                cand = sorted(set(classes) - taken)
                x = {"mass": [math.log1p(classes[n]["mass"]) for n in cand],
                     "size": [math.log1p(classes[n]["size"]) for n in cand],
                     "home": [math.log1p(edits.get(n, 0)) for n in cand],
                     "sinew": [math.log1p(sinew_lag.get(n, 0)) for n in cand]}
                z = sum(t.choice[f] * np.array(x[f]) for f in t.choice)
                if cv:
                    z = z + np.array([cv["roles"][classes[n]["role"]] + cv["kin"] * math.log1p(classes[n]["kinds"].get(kind, 0))
                                      for n in cand])
                if rd:
                    z = z + rd["weight"] * np.array([n in seen for n in cand], float)
                p = np.exp(z - z.max())
                k = cand[rng.choice(len(cand), p=p / p.sum())]
                born = False
            taken.add(k)
            c = classes[k]
            forced = False
            if not born:
                f = t.forcing
                z = (f["one"] + f["sinew"] * math.log1p(sinew_lag.get(k, 0)) + f["mass"] * math.log1p(c["mass"])
                     + f["size"] * math.log1p(c["size"]) + f["mutative"] * mutative + f["stage"] * stage + c["trait"])
                forced = rng.random() < _logistic(z)
            gain = int(rng.poisson(t.gain_forced if forced else t.gain_chosen))
            new_members = [f"m{member_n + i}" for i in range(gain)]
            member_n += gain
            old = c["members"][:int(rng.integers(0, len(c["members"]) + 1))] if c["members"] else []
            c["members"] += new_members
            lines = int(3 + rng.poisson(5))
            rows_here.append(_row(cp, k, born, lines, forced, old + new_members, new=True))
            if cv:
                rows_here[-1]["method_annotations"] = kind
                c["kinds"][kind] = c["kinds"].get(kind, 0) + 1
        placements += rows_here
        bound: dict[str, set | None] = {}
        for r in rows_here:
            c = classes[r["cls"]]
            if r["new_lines"]:
                c["mass"] += 1
            c["size"] += r["added"]
            placed_by.setdefault(cp, {})[r["cls"]] = placed_by.setdefault(cp, {}).get(r["cls"], 0) + 1
            got = bound.get(r["cls"]) or set()
            got.update(r["members"].split())
            bound[r["cls"]] = got
        # sinew after this checkpoint, the measurement's own way
        for k, got in sorted(bound.items()):
            sinew_rows.append(tracker.add(cp, k, got, len(classes[k]["members"]) + 1))
    write_csv(out / "units.csv", units)
    write_csv(out / "placements.csv", placements, PLACEMENT_FIELDS)
    write_csv(out / "classes.csv", class_rows, CLASS_FIELDS)
    write_csv(out / "sinew.csv", sinew_rows, SINEW_FIELDS)
    if rd:
        import json
        write_csv(out / "sessions" / "reads.csv", read_rows, ["cp", "path"])
        (out / "sessions" / "sessions.json").write_text(json.dumps(sessions) + "\n")


def _row(cp, k, born, lines, forced, members, new: bool) -> dict:
    return {"cp": cp, "cls": k, "path": k + ".java", "type": k.split("/")[-1], "signature": f"m{cp}()",
            "host_new": born, "class_new": born, "injected": False, "pre_positions": 0, "added": lines, "moved": 0,
            "removed": 0, "edits": 0 if new else 1, "replacement": False, "placed": True, "intrudes": False,
            "new_lines_simple": new, "new_lines": new, "choice_class": 0 if forced else "", "forced": forced,
            "held_by": "own" if forced else "", "forced_necessity": forced, "params_injected": 0,
            "binding_method": 0, "binding_class": len(members), "members": " ".join(members)}


def dataset(root: Path, arms: dict[str, Truth], chains: int, seed: int) -> Path:
    """A synthetic data set: ``chains`` chains per arm under root/<arm>-chain<n>/."""
    rng = np.random.default_rng(seed)
    for arm, t in arms.items():
        for n in range(chains):
            chain(t, rng, root / f"{arm}-chain{n}")
    return root
