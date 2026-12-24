"""Convention or mass (PLAN.md §11 row 31): how much of mass's weight is where each kind of code goes.

Readings, not tests (no prediction, no gate; D13 decides before the tag whether any becomes a
hypothesis). Each form is read alike.

- **(a) Mass within role.** Part 2 refitted beside the core model, which is unchanged: the core forces
  plus a constant for each role (``role:<role>``, against the arm's most common role) and kin
  (log(1 + the candidate's methods of the unit's kinds of new code)). Read: mass's weight with role and
  kin in, over its weight in the core model; near 1 mass pulls beyond the convention, near 0 what was
  read as mass is where each kind of code goes. Only choices with a rival (another class of the chosen
  class's role in the tree) tell the two apart, so the same is read on them alone, beside all choices.
  A role no choice of the arm ever took has a constant at minus infinity: its candidates are left out
  of the refit's choice sets, which is that limit exactly (their probability is 0), and counted.
- **(b) A second class of a role.** A class first in the tree after the first tree read, born into a
  role that already held a class with code of the same kind (data.load_cluster's ``seconds``): of the
  later choices of new code of a shared kind into it or the older classes of its role, the share that
  went to it, against the share the core model predicts for it among them. Above the prediction, the
  code divides by something mass does not see; at it, mass.
- Beside (a), as a reading: the same ratio with kin read under the other kind (by default the
  method's own annotations alone, without its parameters'; ``convention_kind_params`` flips which is
  the reading and which is beside it).
- The share of new-lines placements whose kind is ``plain`` (where it is near 1, kin says little and
  the role carries the reading).

- **(c) Salience**, on runs that kept the agent's sessions (sessions.py: a class is read when the
  session printed its file before its first edit). A read term added to (a)'s refit: mass's weight
  with it over without it, on the units with a session; the read term's own weight; and the chance a
  class is read on its mass, a binary logit on log(1 + mass) over the candidates of those units (a
  slope above 0: agents look most at the classes that already took most code), reported with the
  chance at mass 0, 1, 4 and 16. Coverage: the share of a form's units whose session was found and
  parsed. **The bound**, as the row states: agents read a class because they mean to change it as well
  as before choosing it, so reading only what was read before the first edit bounds the pull of
  looking; it does not separate it from the choice. Histories keep no sessions: (c) is not available.

Role, kind and kin are formed in data.py (``role_of``, ``kind_of``, ``method_kinds``) from the raw
declarations the measurement records (MEASURE_VERSION 9). Tables measured before it carry none: the
readings then say so.
"""

from __future__ import annotations

import numpy as np

from . import fitting, parts
from .data import CORE, Cluster, transform, usable

MASS = "mass"


def declared(clusters: list[Cluster]) -> bool:
    return bool(clusters) and all(c.declared for c in clusters)


def _groups(clusters: list[Cluster], where=None):
    """The choices grouped by (chain, unit) as data.choice_matrix groups them: [(cluster, [choices])]."""
    out = []
    for c in clusters:
        by_cp: dict[int, list] = {}
        for ch in c.choices:
            if not ch.born and (where is None or where(ch)):
                by_cp.setdefault(ch.cp, []).append(ch)
        for cp, chs in sorted(by_cp.items()):
            k = len(chs[0].cand)
            if k < 2 or len(chs) >= k:
                continue
            out.append((c, chs))
    return out


def reference_role(clusters: list[Cluster]) -> str | None:
    """The arm's most common role over the candidates of its choices: the role whose constant is 0."""
    n: dict[str, int] = {}
    for _, chs in _groups(clusters):
        for r in chs[0].roles:
            n[r] = n.get(r, 0) + 1
    return max(sorted(n), key=n.get) if n else None


def role_matrix(clusters: list[Cluster], where=None, ref: str | None = None, kin: str = "kin", read: bool = False):
    """The refit's long data: the core forces (as part 2 reads them), kin and a constant per role
    (indicators, against ``ref``). Candidates of a role no choice here took are left out (see the module
    docstring). Returns X, names, group, chosen, cluster, and how many candidate rows were left out."""
    groups = _groups(clusters, where)
    taken = {chs[0].roles[ch.chosen_index] for _, chs in groups for ch in chs}
    roles = sorted(r for r in taken if r != ref)
    names = list(CORE) + ["kin"] + (["read"] if read else []) + [f"role:{r}" for r in roles]
    col = {r: len(CORE) + 1 + int(read) + j for j, r in enumerate(roles)}
    Xs, gs, ys, cl = [], [], [], []
    dropped = 0
    for g, (c, chs) in enumerate(groups):
        first = chs[0]
        keep = np.array([r in taken for r in first.roles])
        dropped += int((~keep).sum())
        if keep.sum() < 2 or keep.sum() <= len(chs):
            continue
        X = np.zeros((len(first.cand), len(names)))
        for j, f in enumerate(CORE):
            X[:, j] = transform(f, first.feats[f])
        X[:, len(CORE)] = np.log1p(np.clip(np.asarray(getattr(first, kin), float), 0, None))
        if read:
            X[:, len(CORE) + 1] = np.asarray(first.read, float)
        for i, r in enumerate(first.roles):
            if r in col:
                X[i, col[r]] = 1.0
        y = np.zeros(len(first.cand), bool)
        for ch in chs:
            y[ch.chosen_index] = True
        Xs.append(X[keep])
        ys.append(y[keep])
        gs.append(np.full(int(keep.sum()), g))
        cl.append(np.full(int(keep.sum()), c.name, dtype=object))
    if not Xs:
        return np.zeros((0, len(names))), names, np.zeros(0, int), np.zeros(0, bool), np.zeros(0, object), dropped
    return np.vstack(Xs), names, np.concatenate(gs), np.concatenate(ys), np.concatenate(cl), dropped


def fit_role(clusters: list[Cluster], where=None, ref: str | None = None,
             kin: str = "kin", read: bool = False) -> tuple[fitting.Fit | None, int]:
    """Part 2 with role constants and kin beside the core forces (reading a); ``kin="kin_beside"``:
    kin under the other kind (the reading beside it); ``read``: with the read term (reading c)."""
    X, names, g, y, cl, dropped = role_matrix(clusters, where, ref, kin, read)
    if len(g) == 0:
        return None, dropped
    keep = usable(X, g, names)
    if not keep or MASS not in [names[j] for j in keep]:
        return None, dropped
    return fitting.clogit(X[:, keep], g, y, cl, [names[j] for j in keep]), dropped


def _coef(fit: fitting.Fit | None, name: str) -> float | None:
    return fit.coef(name) if fit is not None and name in fit.names else None


def _ratio(a, b):
    return a / b if a is not None and b else None


def seconds_reading(clusters: list[Cluster], core: fitting.Fit | None) -> dict:
    """Reading b: per second class of a role, its later share of the code of a shared kind going to it
    or the older classes of its role, observed and as the core model predicts."""
    obs = pred = 0.0
    n = pairs = 0
    if core is None:
        return {"n": 0, "pairs": 0, "observed": None, "predicted": None}
    for c in clusters:
        by_cls: dict[str, list] = {}
        for ch in c.choices:
            if not ch.born:
                by_cls.setdefault(ch.cls, []).append(ch)
        z_of: dict[int, np.ndarray] = {}
        for s in c.seconds:
            pairs += 1
            group = [s["cls"], *s["older"]]
            kinds = set(s["kinds"])
            for k in group:
                for ch in by_cls.get(k, []):
                    if ch.cp <= s["cp"] or not (ch.kinds & kinds):
                        continue
                    at = {m: i for i, m in enumerate(ch.cand)}
                    present = [m for m in group if m in at]
                    if s["cls"] not in at or len(present) < 2:
                        continue
                    if id(ch) not in z_of:
                        X = np.column_stack([transform(f, ch.feats[f]) for f in core.names])
                        z_of[id(ch)] = X @ core.beta
                    z = z_of[id(ch)][[at[m] for m in present]]
                    p = np.exp(z - z.max())
                    pred += float(p[0] / p.sum())
                    obs += float(ch.cls == s["cls"])
                    n += 1
    return {"n": n, "pairs": pairs, "observed": obs / n if n else None, "predicted": pred / n if n else None}


def with_sessions(clusters: list[Cluster]) -> bool:
    return any(c.sessions for c in clusters)


def _sessioned(ch) -> bool:
    return ch.read is not None


SALIENCE_MASS = (0, 1, 4, 16)


def read_on_mass(clusters: list[Cluster]) -> fitting.Fit | None:
    """Reading c: the chance a candidate's file was read before the first edit, on log(1 + its mass),
    over the candidates of each unit with a session (once a unit, as the choice reads them)."""
    X, y, cl = [], [], []
    for c, chs in _groups(clusters, _sessioned):
        first = chs[0]
        X.append(np.column_stack([np.ones(len(first.cand)), np.log1p(np.asarray(first.feats["mass"], float))]))
        y.append(np.asarray(first.read, float))
        cl.append(np.full(len(first.cand), c.name, dtype=object))
    if not X:
        return None
    y = np.concatenate(y)
    if y.min() == y.max():
        return None
    return fitting.logit(np.vstack(X), y, np.concatenate(cl), ["one", "mass"])


def coverage(clusters: list[Cluster]) -> dict:
    units = sum(len(c.units) for c in clusters)
    parsed = sum(sum(1 for v in c.sessions.values() if v) for c in clusters)
    globs = {g: sum(c.globs.get(f"globs_{g}", 0) for c in clusters) for g in ("expanded", "unmatched", "unresolvable")}
    return {"units": units, "sessions parsed": parsed, "share": parsed / units if units else None, "globs": globs}


def plain_share(clusters: list[Cluster]) -> float | None:
    tot = sum(v for c in clusters for v in c.kind_counts.values())
    return sum(c.kind_counts.get("plain", 0) for c in clusters) / tot if tot else None


def stats(arms: dict[str, list[Cluster]]) -> dict[str, float | None]:
    """The point statistics of readings a and b per arm (the bootstrap redoes them on each draw)."""
    out: dict[str, float | None] = {}
    for a, cl in arms.items():
        if not declared(cl):
            continue
        ref = reference_role(cl)
        core = parts.fit_choice(cl, CORE)
        role, _ = fit_role(cl, ref=ref)
        core_r = parts.fit_choice(cl, CORE, where=lambda ch: ch.rival)
        role_r, _ = fit_role(cl, where=lambda ch: ch.rival, ref=ref)
        m0, m1 = _coef(core, MASS), _coef(role, MASS)
        r0, r1 = _coef(core_r, MASS), _coef(role_r, MASS)
        out[f"{a}: mass, core"] = m0
        out[f"{a}: mass, with role and kin"] = m1
        out[f"{a}: mass ratio"] = _ratio(m1, m0)
        out[f"{a}: kin"] = _coef(role, "kin")
        role_b, _ = fit_role(cl, ref=ref, kin="kin_beside")
        out[f"{a}: mass ratio, kind beside"] = _ratio(_coef(role_b, MASS), m0)
        out[f"{a}: kin, kind beside"] = _coef(role_b, "kin")
        out[f"{a}: mass, core (rival)"] = r0
        out[f"{a}: mass, with role and kin (rival)"] = r1
        out[f"{a}: mass ratio (rival)"] = _ratio(r1, r0)
        out[f"{a}: kin (rival)"] = _coef(role_r, "kin")
        if with_sessions(cl):
            without, _ = fit_role(cl, where=_sessioned, ref=ref)
            withr, _ = fit_role(cl, where=_sessioned, ref=ref, read=True)
            out[f"{a}: salience, mass ratio"] = _ratio(_coef(withr, MASS), _coef(without, MASS))
            out[f"{a}: salience, read"] = _coef(withr, "read")
            lg = read_on_mass(cl)
            out[f"{a}: salience, read on log(1 + mass)"] = _coef(lg, "mass")
            if lg is not None:
                for m in SALIENCE_MASS:
                    out[f"{a}: salience, chance read at mass {m}"] = float(
                        fitting.predict_logit(lg, np.array([1.0, np.log1p(m)])))
        sec = seconds_reading(cl, core)
        out[f"{a}: second, observed"] = sec["observed"]
        out[f"{a}: second, predicted"] = sec["predicted"]
        out[f"{a}: second, observed minus predicted"] = (sec["observed"] - sec["predicted"]
                                                         if sec["observed"] is not None else None)
    return out


def reading(arms: dict[str, list[Cluster]], B: int, seed: int, bootstrap, interval, label: str | None = None,
            kind_params: bool = True) -> dict:
    """Readings a and b per arm with their bootstrap intervals (``bootstrap``, ``interval``: analyse's,
    passed in so the draws resample chains within each stack as every other interval does). A seed of
    its own, so the other readings' draws are unchanged."""
    if not any(declared(cl) for cl in arms.values()):
        return {"note": "not measured: the tables carry no declarations (measured before MEASURE_VERSION 9)"}
    point = stats(arms)
    draws = bootstrap(stats, arms, B, seed, label=label)
    out: dict = {}
    for a, cl in arms.items():
        if not declared(cl):
            out[a] = {"note": "not measured"}
            continue
        ref = reference_role(cl)
        role, dropped = fit_role(cl, ref=ref)
        groups = _groups(cl)
        n = sum(len(chs) for _, chs in groups)
        rival = sum(ch.rival for _, chs in groups for ch in chs)
        sec = seconds_reading(cl, parts.fit_choice(cl, CORE))
        rows = {}
        for k, v in point.items():
            if k.startswith(f"{a}: "):
                lo, hi = interval(draws.get(k, []))
                rows[k[len(a) + 2:]] = {"estimate": v, "lo": lo, "hi": hi, "draws": len(draws.get(k, []))}
        out[a] = {"kind": "method and parameter annotations" if kind_params else "method annotations alone",
                  "kind beside": "method annotations alone" if kind_params else "method and parameter annotations",
                  "reference role": ref, "choices": n, "choices with a rival": rival,
                  "share with a rival": rival / n if n else None, "share plain": plain_share(cl),
                  "kinds": dict(sorted({k: sum(c.kind_counts.get(k, 0) for c in cl)
                                        for c in cl for k in c.kind_counts}.items(), key=lambda kv: -kv[1])[:15]),
                  "candidates of roles never chosen, left out": dropped,
                  "second classes": sec["pairs"], "second choices": sec["n"],
                  "readings": rows, "with role and kin": role.table() if role else None,
                  "salience": ({"coverage": coverage(cl),
                                "with read": (lambda f: f.table() if f else None)(
                                    fit_role(cl, where=_sessioned, ref=ref, read=True)[0])}
                               if with_sessions(cl) else
                               {"note": "not available: no agent sessions were kept (a history keeps none)"})}
    return out


def report_lines(conv: dict, fmt) -> list[str]:
    """The REPORT.md section."""
    L = ["## Convention or mass (PLAN.md §11 row 31, readings)", ""]
    if "note" in conv:
        return L + [f"{conv['note']}.", ""]
    L += ["Mass's weight in part 2 with a constant per role and kin beside the core forces, over its weight in "
          "the core model: near 1, mass pulls beyond the convention; near 0, it was where each kind of code goes. "
          "Read on every choice and on the choices with a rival of the chosen class's role alone. Reading b: the "
          "share of later code of a shared kind that went to a second class of a role, observed and as the core "
          "model predicts. The row's kind reads the method's and its parameters' annotations; the mass ratio with "
          "kin under the kind beside it (the method's own annotations alone) is the second line, a reading. "
          "Intervals: the cluster bootstrap.", ""]
    for a, v in conv.items():
        if "note" in v:
            L += [f"### {a}", "", f"{v['note']}.", ""]
            continue
        L += [f"### {a}", "",
              f"{v['choices']} class choices into existing classes, {v['choices with a rival']} with a rival "
              f"({fmt(v['share with a rival'])}); share of new code of kind plain {fmt(v['share plain'])}; reference "
              f"role `{v['reference role']}`; {v['candidates of roles never chosen, left out']} candidate rows of roles "
              f"never chosen left out; {v['second classes']} second classes of a role, {v['second choices']} later "
              f"choices among them.", "", "| Reading | Estimate | 95% interval |", "|---|---|---|"]
        order = ["mass ratio", "mass ratio, kind beside", "salience, mass ratio"]
        rows = sorted(v["readings"].items(), key=lambda kv: (order.index(kv[0]) if kv[0] in order else len(order)))
        for k, r in rows:
            if k.endswith("kind beside"):
                k = f"{k} ({v['kind beside']})"
            L.append(f"| {k} | {fmt(r['estimate'])} | {fmt(r['lo'])} to {fmt(r['hi'])} |")
        sal = v["salience"]
        if "note" in sal:
            L += ["", f"Salience (c): {sal['note']}."]
        else:
            cv = sal["coverage"]
            L += ["", f"Salience (c): sessions found and parsed for {cv['sessions parsed']} of {cv['units']} units "
                  f"({fmt(cv['share'])}); their globs {cv['globs']['expanded']} expanded against the checkpoint's tree, "
                  f"{cv['globs']['unmatched']} matching nothing, {cv['globs']['unresolvable']} unresolvable. The read rows above: mass's weight with the read term over without it, on "
                  "those units; the read term's weight; the chance a class is read, a logit on log(1 + mass). A bound, "
                  "not a separation: agents read a class because they mean to change it as well as before choosing "
                  "it, so what was read before the first edit bounds the pull of looking."]
        L.append("")
    return L
