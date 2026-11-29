"""Both arms in one conditional logit, each measure with its own weight per arm; the arm difference
(Spring minus OfficeFloor) per measure and per group, with chain-clustered errors."""
import sys, os, math
from fit import load, fit, inverse
MODE = os.environ.get("MODE", "addition")
TERMS = ["volume", "methods", "largest", "raw_gini", "calls", "intcalls", "forced", "members"]
GROUPS = {"size": ["volume", "methods"], "shape": ["largest", "raw_gini", "calls", "intcalls"],
          "feedback": ["forced"], "sinew": ["members"]}

def gammq(a, x):
    """Upper regularised incomplete gamma Q(a, x), for the chi-square p-value."""
    if x <= 0: return 1.0
    if x < a + 1:
        s = t = 1.0 / a; n = a
        for _ in range(500):
            n += 1; t *= x / n; s += t
            if abs(t) < abs(s) * 1e-12: break
        return 1 - s * math.exp(-x + a * math.log(x) - math.lgamma(a))
    b = x + 1 - a; c = 1e300; d = 1 / b; h = d
    for i in range(1, 500):
        an = -i * (i - a); b += 2; d = an * d + b; c = b + an / c; d = 1 / d; h *= d * c
        if abs(d * c - 1) < 1e-12: break
    return math.exp(-x + a * math.log(x) - math.lgamma(a)) * h

def chi2_p(x, df): return gammq(df / 2, x / 2)

def wald(b, cov, idx_s, idx_o):
    d = [b[i] - b[j] for i, j in zip(idx_s, idx_o)]
    V = [[cov[i][k] - cov[i][l] - cov[j][k] + cov[j][l] for k, l in zip(idx_s, idx_o)] for i, j in zip(idx_s, idx_o)]
    Vi = inverse(V)
    return sum(d[a] * Vi[a][c] * d[c] for a in range(len(d)) for c in range(len(d)))

for a in sys.argv[1:]:
    ev = []
    for arm, tag in (("spring", "S"), ("officefloor", "O")):
        for e in load(a, arm):
            if e["born"] or e["addition"] != (MODE == "addition"):
                continue
            for n, f in e["feats"].items():
                for t in TERMS:
                    f[f"{t}_{tag}"] = f[t]; f[f"{t}_{'O' if tag == 'S' else 'S'}"] = 0
            e["arm"] = tag; ev.append(e)
    ns = sum(e["arm"] == "S" for e in ev); no = len(ev) - ns
    if min(ns, no) < 25:
        print(f"== {a}: too few ({ns} Spring, {no} OfficeFloor)"); continue
    keys = [f"{t}_S" for t in TERMS] + [f"{t}_O" for t in TERMS]
    b, ll, se, n = fit(ev, keys); cov = fit.cov; P = len(TERMS)
    print(f"== {a}, forced {MODE}s: Spring {ns}, OfficeFloor {no}")
    print(f"   {'measure':10s} {'Spring':>14s} {'OfficeFloor':>14s} {'difference [95%]':>24s}")
    for i, t in enumerate(TERMS):
        j = i + P; d = b[i] - b[j]; sd = math.sqrt(max(cov[i][i] + cov[j][j] - 2 * cov[i][j], 0))
        flag = " *" if abs(d) > 1.96 * sd else ""
        print(f"   {t.replace('raw_',''):10s} {b[i]:6.2f} ±{1.96*se[i]:5.2f} {b[j]:6.2f} ±{1.96*se[j]:5.2f}"
              f"   {d:6.2f} [{d-1.96*sd:6.2f}, {d+1.96*sd:6.2f}]{flag}")
    out = []
    for g, ts in GROUPS.items():
        ix = [TERMS.index(t) for t in ts]
        w = wald(b, cov, ix, [i + P for i in ix])
        out.append(f"{g} chi2={w:.1f} df={len(ix)} p={chi2_p(w, len(ix)):.3g}")
    w = wald(b, cov, list(range(P)), list(range(P, 2 * P)))
    out.append(f"all chi2={w:.1f} df={P} p={chi2_p(w, P):.3g}")
    print("   arms differ? " + "; ".join(out))
