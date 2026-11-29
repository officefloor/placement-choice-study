"""The fits against brute force and statsmodels."""

from itertools import permutations

import numpy as np
import statsmodels.api as sm

from placement_choice.model import fitting


def test_logit_matches_statsmodels():
    rng = np.random.default_rng(1)
    X = np.column_stack([np.ones(500), rng.normal(size=500), rng.normal(size=500)])
    y = (rng.random(500) < 1 / (1 + np.exp(-(X @ [0.3, 1.0, -0.5])))).astype(float)
    cl = np.repeat(np.arange(25), 20)
    f = fitting.logit(X, y, cl, ["one", "a", "b"])
    r = sm.Logit(y, X).fit(disp=0, cov_type="cluster", cov_kwds={"groups": cl})
    assert np.allclose(f.beta, r.params, atol=1e-6)
    # statsmodels also multiplies by (n - 1) / (n - k); ours applies only G / (G - 1), as survival does
    n, k = X.shape
    assert np.allclose(f.se * np.sqrt((n - 1) / (n - k)), r.bse, rtol=1e-6)


def _set_prob(z, S):
    total = 0.0
    for perm in permutations(S):
        avail = list(range(len(z)))
        p = 1.0
        for k in perm:
            p *= np.exp(z[k]) / np.exp(z[avail]).sum()
            avail.remove(k)
        total += p
    return total


def test_set_likelihood_matches_brute_force_and_its_gradient():
    rng = np.random.default_rng(2)
    X = rng.normal(size=(7, 2))
    S = np.array([1, 4, 5])
    b = np.array([0.4, -0.7])
    orders, scale = fitting._orders(len(S), rng)
    ll, g, H = fitting._set_terms(X, S, b, orders, scale)
    assert np.isclose(ll, np.log(_set_prob(X @ b, S)))
    eps = 1e-6
    for j in range(2):
        d = np.zeros(2)
        d[j] = eps
        num = (fitting._set_terms(X, S, b + d, orders, scale)[0] - fitting._set_terms(X, S, b - d, orders, scale)[0]) / (2 * eps)
        assert np.isclose(num, g[j], atol=1e-5)
        gnum = (fitting._set_terms(X, S, b + d, orders, scale)[1] - fitting._set_terms(X, S, b - d, orders, scale)[1]) / (2 * eps)
        assert np.allclose(gnum, H[:, j], atol=1e-4)


def test_clogit_recovers_weights_on_single_choices():
    rng = np.random.default_rng(3)
    beta = np.array([1.0, -0.5])
    Xs, gs, ys, cs = [], [], [], []
    for g in range(2000):
        X = rng.normal(size=(8, 2))
        p = np.exp(X @ beta)
        k = rng.choice(8, p=p / p.sum())
        y = np.zeros(8, bool)
        y[k] = True
        Xs.append(X), gs.append(np.full(8, g)), ys.append(y), cs.append(np.full(8, g // 50))
    f = fitting.clogit(np.vstack(Xs), np.concatenate(gs), np.concatenate(ys), np.concatenate(cs), ["a", "b"])
    assert f.converged
    assert np.all(np.abs(f.beta - beta) < 3 * f.se)
