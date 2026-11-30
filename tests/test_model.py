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
