"""Following each problem's own lines through a chain or history (PLAN.md §3, "New lines / edit").

A placement is **new lines** when it adds lines and changes or removes none of the lines already
there. The finer rule (placement-gravity-study §4.4) also makes it an edit when it inserts a line
between the first and the last of an earlier problem's lines still present in the host: code wedged
into another problem's code is not placed fresh, it is woven in.

To read that, each host's lines are followed from unit to unit with the instrument's line facts
(``pair``, ``kinds``, ``hash``, ``before_hash`` of each host record):

- an unchanged line keeps its owners; an edited line keeps them and gains the editor;
- moved code carries its owners (matched by identical text within the unit);
- a renamed, moved or re-signatured method carries its lines to its new key.

An owner is the unit that placed the line. Ported from placement-gravity-study's ``lines.follow``,
reduced to what this study reads.
"""

from __future__ import annotations

from collections import Counter

Key = tuple[str, str, str]          # (path, type, signature)
NONE: frozenset = frozenset()


class Intrusions:
    """The line ownership across units, one unit at a time. ``add`` takes a unit's records in order and
    returns (unit number, host key) -> whether the unit's code was inserted between earlier lines. The
    state carries from unit to unit, so units must be fed in order."""

    def __init__(self):
        self.arrays: dict[Key, list[frozenset]] = {}

    def add(self, unit: str, recs: list[dict]) -> dict[tuple[int, Key], bool]:
        recs = [r for r in recs if r["kind"] in ("host", "removed", "carried")]
        if not recs:
            return {}
        j = int(unit[2:])
        out: dict[tuple[int, Key], bool] = {}
        olds: list[list[frozenset] | None] = []
        for r in recs:
            if r["kind"] == "host" and r["host_new"]:
                olds.append(None)
                continue
            key = ((r["before_path"], r["before_type"], r["before_signature"])
                   if r["kind"] != "removed" else (r["path"], r["type"], r["signature"]))
            n = r["positions"] if r["kind"] == "carried" else r["pre_positions"]
            old = self.arrays.pop(key, None)
            olds.append(old if old is not None and len(old) == n else [NONE] * n)
        wanted = Counter(h for r in recs if r["kind"] == "host"
                         for h, k in zip(r["hash"], r["kinds"]) if k in (1, 2))
        pool: dict[int, list[frozenset]] = {}
        gone: list[set[int]] = []
        for r, old in zip(recs, olds):
            removed: set[int] = set()
            if r["kind"] == "removed" or (r["kind"] == "host" and not r["host_new"]):
                kept = set() if r["kind"] == "removed" else {b for b in r["pair"] if b >= 0}
                for b, h in enumerate(r["before_hash"]):
                    if b in kept:
                        continue
                    if wanted[h] > 0:
                        wanted[h] -= 1
                        pool.setdefault(h, []).append(old[b])
                    else:
                        removed.add(b)
            gone.append(removed)
        for r, old, removed in zip(recs, olds, gone):
            if r["kind"] == "removed":
                continue
            key = (r["path"], r["type"], r["signature"])
            if r["kind"] == "carried":
                self.arrays[key] = old
                continue
            pair, kinds = r["pair"], r["kinds"]
            new: list[frozenset] = [NONE] * len(kinds)
            inserted: list[int] = []
            i, last = 0, -1
            while i < len(kinds):
                if kinds[i] == -1:
                    new[i] = old[pair[i]]
                    last = pair[i]
                    i += 1
                    continue
                e = i
                while e < len(kinds) and kinds[e] != -1:
                    e += 1
                nxt = pair[e] if e < len(kinds) else (len(old) if old is not None else 0)
                replaced = [b for b in range(last + 1, nxt) if b in removed]
                for a in range(i, e):
                    if kinds[a] == 0:
                        if replaced:
                            new[a] = old[replaced.pop(0)] | {j}
                        else:
                            new[a] = frozenset({j})
                            inserted.append(a)
                    elif kinds[a] in (1, 2) and pool.get(r["hash"][a]):
                        new[a] = pool[r["hash"][a]].pop(0)
                i = e
            span: dict[int, list[int]] = {}
            for a, owners in enumerate(new):
                for o in owners:
                    if o != j:
                        s = span.setdefault(o, [a, a])
                        s[1] = a
            out[(j, key)] = any(lo < a < hi for a in inserted for lo, hi in span.values())
            self.arrays[key] = new
        return out


def intrusions(records: list[dict]) -> dict[tuple[int, Key], bool]:
    """(unit number, host key after the unit) -> whether the unit's code in that host was inserted
    between the lines of an earlier unit's code still there. Only hosts that existed before the unit
    can be intruded on; a new host maps to False. The all-at-once wrapper over ``Intrusions``."""
    units: dict[str, list[dict]] = {}
    for r in records:
        if r["kind"] in ("host", "removed", "carried"):
            units.setdefault(r["unit"], []).append(r)
    tracker = Intrusions()
    out: dict[tuple[int, Key], bool] = {}
    for unit in sorted(units, key=lambda u: int(u[2:])):
        out.update(tracker.add(unit, units[unit]))
    return out
