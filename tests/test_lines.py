"""§3's finer rule: a line inserted between an earlier problem's lines is an edit."""

from placement_choice.lines import Intrusions, intrusions


def host(unit, sig, new, pre, kinds, pair, hashes, before_hash):
    return {"kind": "host", "unit": unit, "path": "A.java", "type": "A", "signature": sig, "host_new": new,
            "before_path": None if new else "A.java", "before_type": None if new else "A",
            "before_signature": None if new else sig, "pre_positions": pre, "kinds": kinds, "pair": pair,
            "hash": hashes, "before_hash": before_hash}


def test_insertion_between_an_earlier_problems_lines_intrudes():
    r1 = host("cp1", "m()", True, 0, [0, 0, 0], [-1, -1, -1], [1, 2, 3], [])
    # cp2 inserts one line between the second and third of cp1's lines
    r2 = host("cp2", "m()", False, 3, [-1, -1, 0, -1], [0, 1, -1, 2], [1, 2, 9, 3], [1, 2, 3])
    # cp3 appends after them: not an intrusion
    r3 = host("cp3", "m()", False, 4, [-1, -1, -1, -1, 0], [0, 1, 2, 3, -1], [1, 2, 9, 3, 7], [1, 2, 9, 3])
    out = intrusions([r1, r2, r3])
    key = ("A.java", "A", "m()")
    assert out[(1, key)] is False
    assert out[(2, key)] is True
    assert out[(3, key)] is False

    tracker = Intrusions()
    streamed = {}
    for r in (r1, r2, r3):
        streamed.update(tracker.add(r["unit"], [r]))
    assert streamed == out                                  # one unit at a time, the same reading
