"""Two-part model. Part 1: where new lines go (conditional logit, as nl.py, both problem kinds
together, home zero for additive). Part 2: whether a new-line placement into an existing class is
forced (binary logit) on the class's sinew, mass and size, the problem kind and the stream half.
The loop: sinew gained per placement, forced or not, and the sinew at which half are forced."""
import sys, math, collections
from nl import load
from fit import fit, solve, inverse

def logit(rows, keys, iters=60):
    """rows: (y, {key: x}, cluster). Newton with step-halving; chain-clustered errors."""
    p = len(keys); b = [0.0] * p
    def step(b):
        ll = 0.0; g = [0.0] * p; H = [[0.0] * p for _ in range(p)]; gc = collections.defaultdict(lambda: [0.0] * p)
        for y, x, c in rows:
            v = [x[k] for k in keys]; z = sum(bi * vi for bi, vi in zip(b, v))
            pr = 1 / (1 + math.exp(-z)) if z > -30 else 1e-13
            pr = min(max(pr, 1e-13), 1 - 1e-13)
            ll += y * math.log(pr) + (1 - y) * math.log(1 - pr)
            for i in range(p):
                g[i] += (y - pr) * v[i]; gc[c][i] += (y - pr) * v[i]
                for j in range(p):
                    H[i][j] -= pr * (1 - pr) * v[i] * v[j]
        return ll, g, H, gc
    ll, g, H, gc = step(b)
    for _ in range(iters):
        d = solve([[-h for h in r] for r in H], g); t = 1.0
        while True:
            nb = [bi + t * di for bi, di in zip(b, d)]; nll, ng, nH, ngc = step(nb)
            if nll >= ll - 1e-9 or t < 1e-6: break
            t /= 2
        mv = max(abs(t * x) for x in d); b, ll, g, H, gc = nb, nll, ng, nH, ngc
        if mv < 1e-8: break
    Hi = inverse([[-h for h in r] for r in H]); G = len(gc)
    meat = [[sum(v[i] * v[j] for v in gc.values()) for j in range(p)] for i in range(p)]
    cov = [[G / (G - 1) * sum(Hi[i][a] * meat[a][c] * Hi[c][j] for a in range(p) for c in range(p)) for j in range(p)] for i in range(p)]
    return b, [math.sqrt(max(cov[i][i], 0)) for i in range(p)], cov

KEYS = ["one", "sinew", "mass", "size", "mutative", "late"]
for a in sys.argv[1:]:
    print(f"=== {a}")
    for arm in ("spring", "officefloor"):
        ev = load(a, arm)
        for e in ev:
            for f in e["feats"].values():
                f["home"] = f["home"] if e["mutative"] else 0
        # Part 1
        k1 = ["volume", "methods", "largest", "raw_gini", "calls", "intcalls", "raw_handler", "mass", "members", "home"]
        b1, _, se1, _ = fit(ev, k1)
        p1 = "  ".join(f"{k.replace('raw_','')}={x:.2f}±{1.96*s:.2f}" for k, x, s in zip(k1, b1, se1))
        # Part 2
        rows = []; gain = {True: [], False: []}; top = collections.defaultdict(int)
        for e in ev:
            if e["born"]: continue
            f = e["feats"][e["chosen"]]
            x = {"one": 1.0, "sinew": math.log1p(f["members"]), "mass": math.log1p(f["mass"]),
                 "size": math.log1p(f["volume"]), "mutative": float(e["mutative"]), "late": float(e["late"])}
            rows.append((1 if e["forced"] else 0, x, e["chain"]))
            gain[e["forced"]].append(e["dsinew"])
            top[(e["chain"], e["chosen"])] = max(top[(e["chain"], e["chosen"])], f["members"] + e["dsinew"])
        b, se, cov = logit(rows, KEYS)
        n = len(rows); mean = {k: sum(r[1][k] for r in rows) / n for k in KEYS}
        # sinew at which half are forced, other terms at their means
        rest = sum(b[i] * mean[k] for i, k in enumerate(KEYS) if k != "sinew")
        half = math.exp(-rest / b[1]) - 1 if b[1] > 0 else float("inf")
        gf = sum(gain[True]) / max(len(gain[True]), 1); gu = sum(gain[False]) / max(len(gain[False]), 1)
        def p_at(s):
            z = rest + b[1] * math.log1p(s); return 1 / (1 + math.exp(-z))
        # deterministic walk: placements into one class from sinew 0
        s = 0.0; walk = []
        for i in range(1, 201):
            pr = p_at(s); s += pr * gf + (1 - pr) * gu
            if i in (5, 10, 20, 50, 100, 200): walk.append(f"{i}: sinew {s:4.1f}, forced {100*p_at(s):3.0f}%")
        past = sum(1 for v in top.values() if v >= half); classes = len(top)
        print(f"== {arm}: {n} new-line placements into existing classes, {100*sum(r[0] for r in rows)/n:.0f}% forced")
        print(f"   part 1 (where):  {p1}")
        print("   part 2 (forced): " + "  ".join(f"{k}={x:.2f}±{1.96*s_:.2f}" for k, x, s_ in zip(KEYS, b, se)))
        print(f"   loop: sinew gained per forced placement {gf:.2f}, per chosen placement {gu:.2f}; "
              f"half forced at sinew {half:.1f}; classes reaching it {past} of {classes}")
        print(f"   walk from sinew 0 (placements into one class): " + "; ".join(walk))
