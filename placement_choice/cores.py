"""Sinew from changes (PLAN.md §3, §11 row 7): what the changes into a class keep coming back to.

A class's internals are seen only through how it moves under change, never by reading its code. For
one class, each **change** (a unit that placed code in it) binds a set of the class's members (fields
and methods). From those sets alone:

1. **Core members.** If each change drew its members at random from the class's ``M`` members (as
   many as it really bound), a member would be re-used by a change with probability p = mean members
   bound per change / M. A member re-used by more changes than chance allows (binomial upper tail,
   Holm at ``ALPHA`` over the M members) is a core member. A member used by a single change is never
   one: a change of one is not change.
2. **Cores.** Core members used by the same changes belong together. Two problem spaces sharing one
   class show as core members that **avoid** each other: used together less than chance predicts
   from how often each is used (hypergeometric). Core members are joined by average linkage on that
   association, always the least-avoiding pair of groups first, until every remaining pair of groups
   avoids each other (mean z below the one-sided critical value). A member used by every change
   cannot separate cores (chance already puts it everywhere): it belongs to every core.
3. **Kinds.** ``gas`` (no core member), ``single`` (one core), ``several`` (two or more: two masses in
   one space), ``early`` (no core member, and too few changes for one to show: even a member used by
   every change would not beat chance).
4. **Sinew** is the re-use summed over the core members (a class with two cores scores more than one
   with one); **veins** are the other members bound.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

import numpy as np
from scipy.stats import binom, norm

ALPHA = 0.05
Z_AVOID = float(norm.isf(ALPHA))


@dataclass
class Reading:
    sinew: int
    core: list[str]
    cores: int
    veins: int
    kind: str
    changes: int


def _association(a: str, b: str, uses: list[set[str]], r: Counter) -> float:
    """How far a and b are used together above (positive) or below (negative) chance, in standard
    deviations of the hypergeometric count given how often each is used."""
    n = len(uses)
    both = sum(1 for u in uses if a in u and b in u)
    ra, rb = r[a], r[b]
    mean = ra * rb / n
    var = ra * rb * (n - ra) * (n - rb) / (n * n * (n - 1)) if n > 1 else 0.0
    return (both - mean) / var ** 0.5 if var > 0 else 0.0


def group(core: list[str], uses: list[set[str]], r: Counter) -> list[list[str]]:
    """The cores: core members grouped by average linkage, split only where groups avoid each other."""
    n = len(uses)
    universal = [m for m in core if r[m] == n]
    rest = [m for m in core if r[m] < n]
    if not rest:
        return [sorted(core)] if core else []
    z = {(a, b): _association(a, b, uses, r) for i, a in enumerate(rest) for b in rest[i + 1:]}
    link = lambda a, b: z.get((a, b), z.get((b, a)))
    groups = [[m] for m in rest]
    while len(groups) > 1:
        best, best_z = None, -np.inf
        for i in range(len(groups)):
            for j in range(i + 1, len(groups)):
                v = float(np.mean([link(a, b) for a in groups[i] for b in groups[j]]))
                if v > best_z:
                    best, best_z = (i, j), v
        if best_z < -Z_AVOID:
            break
        i, j = best
        groups[i] += groups.pop(j)
    return [sorted(g + universal) for g in groups]


def classify(uses: list[set[str]], members: int = 0) -> Reading:
    """The sinew of one class from the member sets its changes bound (``members``: how many members
    the class has; at least those ever bound)."""
    n = len(uses)
    bound = set().union(*uses) if uses else set()
    if n == 0:
        return Reading(0, [], 0, 0, "early", 0)
    m_total = max(int(members), len(bound), 1)
    p = min(float(np.mean([len(u) for u in uses])) / m_total, 1 - 1e-9)
    r = Counter(m for u in uses for m in u)
    names = sorted(r)
    reuse = np.array([r[m] for m in names])
    pv = np.where(reuse >= 2, binom.sf(reuse - 1, n, p), 1.0)
    core = []
    for i, k in enumerate(np.argsort(pv, kind="stable")):
        if pv[k] <= ALPHA / (m_total - i):
            core.append(names[k])
        else:
            break
    if not core:
        early = n < 2 or p ** n > ALPHA / m_total
        return Reading(0, [], 0, len(bound), "early" if early else "gas", n)
    groups = group(core, uses, r)
    return Reading(int(sum(r[m] for m in core)), sorted(core), len(groups), len(bound) - len(core),
                   "single" if len(groups) == 1 else "several", n)


class Tracker:
    """Sinew per class as units arrive, oldest first (the measurement and the synthetic chains both
    use it, so a simulated force is defined exactly as the measured one)."""

    def __init__(self):
        self.uses: dict[str, list[set[str]]] = {}
        self.changes: dict[str, int] = {}
        self.sinew: dict[str, int] = {}

    def add(self, cp: int, cls: str, bound: set[str] | None, members: int = 0) -> dict:
        """One unit that changed ``cls``: ``bound`` the members its placed code bound (None: the unit
        only edited or removed lines, placing no code)."""
        if bound is not None:
            self.uses.setdefault(cls, []).append(set(bound))
        self.changes[cls] = self.changes.get(cls, 0) + 1
        rd = classify(self.uses.get(cls, []), members)
        before = self.sinew.get(cls, 0)
        self.sinew[cls] = rd.sinew
        return {"cp": cp, "cls": cls, "sinew": rd.sinew, "gained": rd.sinew - before, "changes": self.changes[cls],
                "placed_changes": rd.changes, "core_members": len(rd.core), "cores": rd.cores, "veins": rd.veins,
                "kind": rd.kind, "core": " ".join(rd.core)}
