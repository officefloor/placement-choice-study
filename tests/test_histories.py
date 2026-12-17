from placement_choice.histories import schedule


def _row(name: str, nloc) -> dict:
    return {"full_name": name, "nloc": str(nloc)}


def test_largest_read_alone_and_the_rest_by_workers_smallest_first():
    """3 December 2026: camel and soot were each killed while another huge repository shared the 14 GB
    machine, so the largest go one at a time. 17 December 2026: smallest first, so results come early."""
    rows = [_row("small-a", 10), _row("large-a", 500), _row("small-b", 30),
            _row("large-b", 200), _row("small-c", 20)]
    solo, parts = schedule(rows, workers=2, solo_nloc=100)
    assert [r["full_name"] for r in solo] == ["large-b", "large-a"]
    assert [[r["full_name"] for r in part] for part in parts] == [["small-a", "small-b"], ["small-c"]]
    assert sorted(r["full_name"] for r in solo + [x for p in parts for x in p]) == \
        sorted(r["full_name"] for r in rows)


def test_threshold_is_inclusive_and_rest_splits_round_robin():
    rows = [_row("at", 100), _row("below", 99), _row("also", 100)]
    solo, parts = schedule(rows, workers=3, solo_nloc=100)
    assert [r["full_name"] for r in solo] == ["also", "at"]       # equal size: by name
    assert [[r["full_name"] for r in part] for part in parts] == [["below"]]


def test_all_small_or_all_large():
    small = [_row("a", 1), _row("b", 2)]
    solo, parts = schedule(small, workers=2, solo_nloc=100)
    assert solo == []
    assert [[r["full_name"] for r in part] for part in parts] == [["a"], ["b"]]

    large = [_row("a", 200), _row("b", 300)]
    solo, parts = schedule(large, workers=2, solo_nloc=100)
    assert [r["full_name"] for r in solo] == ["a", "b"]
    assert parts == []


def test_missing_nloc_is_small_and_workers_at_least_one():
    rows = [{"full_name": "unknown"}]
    solo, parts = schedule(rows, workers=0, solo_nloc=1)
    assert solo == []
    assert [[r["full_name"] for r in part] for part in parts] == [["unknown"]]


def test_a_repository_left_to_resume_goes_first_in_its_group():
    rows = [{"full_name": "big", "nloc": 900}, {"full_name": "mid", "nloc": 500},
            {"full_name": "s1", "nloc": 10}, {"full_name": "s2", "nloc": 20}]
    solo, parts = schedule(rows, 1, solo_nloc=400, resume={"mid", "s1"})
    assert [r["full_name"] for r in solo] == ["mid", "big"]
    assert [r["full_name"] for r in parts[0]] == ["s1", "s2"]
