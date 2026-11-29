"""Maximum likelihood for the two models every part uses, with errors grouped by chain or repository.

- ``clogit``: McFadden's conditional logit, P(i) = exp(b·x_i) / Σ_j exp(b·x_j) over each choice's
  candidates.
- ``logit``: the binary logit.

Both by Newton's method with step-halving on the exact gradient and Hessian, and a cluster-robust
(sandwich) covariance, G/(G−1)·H⁻¹ (Σ_g s_g s_gᵀ) H⁻¹, with s_g the score summed over cluster g. The
R cross-check (R/crosscheck.R) fits the same data with survival::clogit and mclogit.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np


@dataclass
class Fit:
    names: list[str]
    beta: np.ndarray
    cov: np.ndarray                 # cluster-robust
    cov_model: np.ndarray           # inverse information
    loglik: float
    n: int                          # choices (clogit) or observations (logit)
    clusters: int
    converged: bool
    extra: dict = field(default_factory=dict)

    @property
    def se(self) -> np.ndarray:
        return np.sqrt(np.clip(np.diag(self.cov), 0, None))

    @property
    def crit(self) -> float:
        """The 97.5% critical value for the cluster-robust intervals: Student's t on G − 1 degrees of
        freedom (Cameron and Miller 2015; with ten chains, 1.96 covers about 85%, as recovery showed)."""
        from scipy.stats import t
        return float(t.ppf(0.975, self.clusters - 1)) if self.clusters > 1 else float("inf")

    def coef(self, name: str) -> float:
        return float(self.beta[self.names.index(name)])

    def table(self) -> list[dict]:
        c = self.crit
        return [{"term": n, "estimate": float(b), "se": float(s), "lo": float(b - c * s), "hi": float(b + c * s)}
                for n, b, s in zip(self.names, self.beta, self.se)]


def _sandwich(Hinv: np.ndarray, scores: np.ndarray, clusters: np.ndarray) -> tuple[np.ndarray, int]:
    uniq, idx = np.unique(clusters, return_inverse=True)
    G = len(uniq)
    S = np.zeros((G, scores.shape[1]))
    np.add.at(S, idx, scores)
    meat = S.T @ S
    adj = G / (G - 1) if G > 1 else 1.0
    return adj * Hinv @ meat @ Hinv, G


def _newton(f, beta0: np.ndarray, iters: int = 100, tol: float = 1e-9):
    beta = beta0.copy()
    ll, g, H = f(beta)
    converged = False
    for _ in range(iters):
        try:
            step = np.linalg.solve(-H, g)
        except np.linalg.LinAlgError:
            step = np.linalg.lstsq(-H, g, rcond=None)[0]
        t = 1.0
        while True:
            nb = beta + t * step
            nll, ng, nH = f(nb)
            if np.isfinite(nll) and nll >= ll - 1e-10:
                break
            t /= 2
            if t < 1e-10:
                nb, nll, ng, nH = beta, ll, g, H
                break
        moved = np.max(np.abs(nb - beta)) if len(beta) else 0.0
        beta, ll, g, H = nb, nll, ng, nH
        if moved < tol or np.max(np.abs(g), initial=0) < 1e-8:
            converged = True
            break
    return beta, ll, g, H, converged


#: A unit's set of chosen classes is summed over every order it could have been drawn in up to this
#: size; beyond it, over this many orders drawn at random (rare: a unit choosing more than six classes
#: that already existed).
EXACT_ORDERS = 6
SAMPLED_ORDERS = 240


def _orders(k: int, rng: np.random.Generator) -> tuple[list[tuple[int, ...]], float]:
    from itertools import permutations
    if k <= EXACT_ORDERS:
        return list(permutations(range(k))), 0.0
    perms = [tuple(rng.permutation(k)) for _ in range(SAMPLED_ORDERS)]
    return perms, float(np.sum(np.log(np.arange(1, k + 1))) - np.log(SAMPLED_ORDERS))


def _set_terms(X: np.ndarray, S: np.ndarray, b: np.ndarray, orders, log_scale: float):
    """Log likelihood, gradient and Hessian of one unit choosing the set S (indices into X) without
    repeats: log Σ over orders π of Π_k exp(z_πk) / Σ_{j not yet drawn} exp(z_j)."""
    z = X @ b
    p = X.shape[1]
    Ls, Gs, Hs = [], [], []
    for perm in orders:
        avail = np.ones(len(z), bool)
        L, g, H = 0.0, np.zeros(p), np.zeros((p, p))
        for k in perm:
            i = S[k]
            za = z[avail]
            m = za.max()
            e = np.exp(za - m)
            tot = e.sum()
            pr = e / tot
            Xa = X[avail]
            xbar = pr @ Xa
            L += z[i] - (m + np.log(tot))
            g += X[i] - xbar
            H -= (Xa * pr[:, None]).T @ Xa - np.outer(xbar, xbar)
            avail[i] = False
        Ls.append(L)
        Gs.append(g)
        Hs.append(H)
    Ls = np.array(Ls)
    m = Ls.max()
    w = np.exp(Ls - m)
    w /= w.sum()
    ll = m + np.log(np.exp(Ls - m).sum()) + log_scale
    grad = sum(wi * gi for wi, gi in zip(w, Gs))
    hess = sum(wi * (Hi + np.outer(gi, gi)) for wi, gi, Hi in zip(w, Gs, Hs)) - np.outer(grad, grad)
    return ll, grad, hess


def clogit(X: np.ndarray, group: np.ndarray, chosen: np.ndarray, cluster: np.ndarray, names: list[str],
           ridge: float = 0.0, seed: int = 0) -> Fit:
    """X: one row per (unit, candidate); group: the unit each row belongs to (rows of a unit
    contiguous); chosen: the classes the unit chose (one or more); cluster: per row, its chain.
    A unit choosing one class is McFadden's conditional logit; one choosing several, without repeats,
    sums over the orders they could have been drawn in. ``ridge`` (default none) adds a small penalty,
    only for simulated data that separates."""
    X = np.asarray(X, float)
    group = np.asarray(group)
    chosen = np.asarray(chosen, bool)
    starts = np.r_[0, np.flatnonzero(np.diff(group)) + 1]
    ends = np.r_[starts[1:], len(group)]
    n = len(starts)
    p = X.shape[1]
    counts = np.add.reduceat(chosen.astype(int), starts)
    if np.any(counts < 1):
        raise ValueError("each unit must choose at least one candidate")
    single = counts == 1
    rows_single = np.repeat(single, ends - starts)
    Xs, gs, ys = X[rows_single], group[rows_single], chosen[rows_single]
    s_starts = np.r_[0, np.flatnonzero(np.diff(gs)) + 1] if len(gs) else np.zeros(0, int)
    s_sizes = np.diff(np.r_[s_starts, len(gs)]) if len(gs) else np.zeros(0, int)
    Xc = Xs[ys]
    rng = np.random.default_rng(seed)
    multi = []
    for gi in np.flatnonzero(~single):
        Xg = X[starts[gi]:ends[gi]]
        S = np.flatnonzero(chosen[starts[gi]:ends[gi]])
        orders, scale = _orders(len(S), rng)
        multi.append((gi, Xg, S, orders, scale))

    def single_terms(b):
        if not len(gs):
            return 0.0, np.zeros(p), np.zeros((p, p)), np.zeros((0, p))
        z = Xs @ b
        zmax = np.maximum.reduceat(z, s_starts)
        e = np.exp(z - np.repeat(zmax, s_sizes))
        tot = np.add.reduceat(e, s_starts)
        pr = e / np.repeat(tot, s_sizes)
        ll = float((Xc @ b).sum() - (zmax + np.log(tot)).sum())
        xbar = np.add.reduceat(pr[:, None] * Xs, s_starts)
        scores = Xc - xbar
        H = -(Xs.T @ (pr[:, None] * Xs)) + xbar.T @ xbar
        return ll, scores.sum(0), H, scores

    def f(b):
        ll, g, H, _ = single_terms(b)
        for _, Xg, S, orders, scale in multi:
            l2, g2, H2 = _set_terms(Xg, S, b, orders, scale)
            ll, g, H = ll + l2, g + g2, H + H2
        return ll - 0.5 * ridge * float(b @ b), g - ridge * b, H - ridge * np.eye(p)

    beta, ll, g, H, conv = _newton(f, np.zeros(p))
    Hinv = np.linalg.pinv(-H)
    scores = np.zeros((n, p))
    _, _, _, sc = single_terms(beta)
    scores[np.flatnonzero(single)] = sc
    for gi, Xg, S, orders, scale in multi:
        scores[gi] = _set_terms(Xg, S, beta, orders, scale)[1]
    cov, G = _sandwich(Hinv, scores, np.asarray(cluster)[starts])
    return Fit(names, beta, cov, Hinv, ll, n, G, conv, {"sets": len(multi)})


def clogit_loglik(X: np.ndarray, group: np.ndarray, chosen: np.ndarray, beta: np.ndarray) -> np.ndarray:
    """Per choice, the log probability of the chosen candidate under ``beta``."""
    X = np.asarray(X, float)
    group = np.asarray(group)
    chosen = np.asarray(chosen, bool)
    starts = np.r_[0, np.flatnonzero(np.diff(group)) + 1]
    sizes = np.diff(np.r_[starts, len(group)])
    z = X @ beta
    zmax = np.maximum.reduceat(z, starts)
    lse = zmax + np.log(np.add.reduceat(np.exp(z - np.repeat(zmax, sizes)), starts))
    return z[chosen] - lse


def logit(X: np.ndarray, y: np.ndarray, cluster: np.ndarray, names: list[str]) -> Fit:
    X = np.asarray(X, float)
    y = np.asarray(y, float)

    def f(b):
        z = X @ b
        ll = float(np.sum(y * z - np.logaddexp(0, z)))
        pr = 1 / (1 + np.exp(-z))
        g = X.T @ (y - pr)
        H = -(X.T @ ((pr * (1 - pr))[:, None] * X))
        return ll, g, H

    beta, ll, g, H, conv = _newton(f, np.zeros(X.shape[1]))
    Hinv = np.linalg.pinv(-H)
    pr = 1 / (1 + np.exp(-(X @ beta)))
    cov, G = _sandwich(Hinv, (y - pr)[:, None] * X, np.asarray(cluster))
    return Fit(names, beta, cov, Hinv, ll, len(y), G, conv)


def predict_logit(fit: Fit, X: np.ndarray) -> np.ndarray:
    from scipy.special import expit
    return expit(np.asarray(X, float) @ fit.beta)
