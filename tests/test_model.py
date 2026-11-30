"""A small recovery run: the fitted forces centre on the true ones (the full check is step02)."""

import numpy as np

from placement_choice.model import recovery
from placement_choice.model.synth import Truth


def test_small_recovery():
    res = recovery.replicate(Truth(), chains=10, seed=11)
    for k in ("choice.mass", "choice.size", "forcing.sinew", "birth.one"):
        r = res[k]
        assert abs(r["est"] - r["true"]) < 4 * r["se"], k
    assert res["loop.forced_minus_chosen"]["est"] > 0          # the loop: forced gains more sinew


def test_within_class_slope_and_the_check_of_the_tests():
    """H3's slope is read within a class (PLAN.md §11 row 10), and the check of the tests runs."""
    from placement_choice.model import parts, size
    truths = size.worlds((0.8, 1.25))["no force"]
    assert truths["A"].trait_sd > 0 and truths["A"].forcing["sinew"] == 0
    settings = {"horizon_share": 0.5, "equivalence_band": [0.8, 1.25]}
    out = size.replicate(truths, chains=4, B=12, seed=3, settings=settings)
    assert {"H1", "H3 slope, both arms", "H3 one law", "H4"} <= set(out)
    assert parts.WITHIN_TERMS[1:3] == ["sinew", "sinew_class"]
