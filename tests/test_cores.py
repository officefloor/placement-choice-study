"""Sinew from changes (cores.py): gas, one core, several cores, too early to tell."""

import numpy as np

from placement_choice import cores


def _changes(rng, n, members, core_of, use=0.8, k=3):
    """n changes into a class of ``members`` members; change c leans on core_of(c) with probability use
    each, then draws members at random up to k."""
    out = []
    for c in range(n):
        u = {m for m in core_of(c) if rng.random() < use}
        free = [f"m{i}" for i in range(members) if f"m{i}" not in u]
        u |= set(rng.choice(free, max(k - len(u), 1), replace=False).tolist())
        out.append(u)
    return out


def test_kinds():
    rng = np.random.default_rng(1)
    one = cores.classify(_changes(rng, 20, 30, lambda c: ["m0", "m1"]), 30)
    assert one.kind == "single" and set(one.core) >= {"m0", "m1"}
    two = cores.classify(_changes(rng, 30, 30, lambda c: ["m0", "m1"] if c % 2 else ["m2", "m3"]), 30)
    assert two.kind == "several" and two.cores == 2
    assert two.sinew > one.sinew * 0.5                           # two cores count, not one weak one
    gas = cores.classify(_changes(rng, 30, 30, lambda c: []), 30)
    assert gas.kind == "gas" and gas.sinew == 0
    assert cores.classify([{"m0"}], 30).kind == "early"         # a change of one is not change


def test_member_used_everywhere_joins_every_core():
    uses = [{"log", "a", "b"} if c % 2 else {"log", "x", "y"} for c in range(24)]
    rd = cores.classify(uses, 40)
    assert rd.kind == "several" and "log" in rd.core


def test_tracker_counts_edits_as_changes():
    t = cores.Tracker()
    r1 = t.add(1, "A", {"x"}, 10)
    r2 = t.add(2, "A", None, 10)                                 # an edit: a change binding nothing
    assert (r1["changes"], r2["changes"], r2["placed_changes"]) == (1, 2, 1)
