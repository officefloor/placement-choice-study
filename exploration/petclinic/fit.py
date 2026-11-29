"""Exploratory: fit a growth model to where forced placements go (scratchpad only).

For each forced placement (choice_class == 0, not a replacement) at checkpoint cp, the candidates are
the classes in the tree before cp (containers.csv, kind class). The chosen class either is not among
them (a new class: a birth) or is one of them. Among existing classes, a conditional logit:
    P(i) = exp(b . x_i) / sum_j exp(b . x_j)
with x = log(1 + mass) for several definitions of mass, so b is the exponent gamma of mass^gamma.
"""
import csv, glob, math, os, random, sys, collections
csv.field_size_limit(10**9)
ROOT = os.path.dirname(os.path.abspath(__file__))

def simple(t):
    t = (t or "").split("<")[0].strip()
    return t.split(".")[-1].split("$")[-1]

def load(analysis, arm):
    """One record per forced placement: (chain, cp, chosen, {class: features}, born)."""
    events = []
    for d in sorted(glob.glob(f"{ROOT}/{analysis}/{arm}-*")):
        hosts = list(csv.DictReader(open(d + "/hosts.csv")))
        cont = collections.defaultdict(dict)
        for r in csv.DictReader(open(d + "/containers.csv")):
            if r["kind"] == "class":
                cont[int(r["cp"])][r["container"]] = r
        forced = collections.defaultdict(list)
        for h in hosts:
            if h.get("choice_class") == "0" and h.get("replacement") != "True":
                forced[int(h["cp"])].append((simple(h.get("before_type") or h["type"]), h.get("host_new") == "True"))
        k = collections.Counter()           # forced placements so far, per class
        ever = set()
        # binding sinew: what the code added to a class so far ties to that class's own members
        ties = collections.Counter(); members = collections.defaultdict(set); fields = collections.defaultdict(set)
        added = collections.defaultdict(list)
        for h in hosts:
            if h.get("replacement") == "True" or int(h.get("net_added") or 0) <= 0:
                continue
            added[int(h["cp"])].append(h)
        done = 0
        for cp in sorted(forced):
            tree = cont.get(cp, {})
            for c2 in sorted(added):
                if done < c2 < cp:
                    for h in added[c2]:
                        t = simple(h["type"]); v = (h.get("binding_class_values") or "").split()
                        ties[t] += len(v); members[t] |= set(v); fields[t] |= {x for x in v if not x.endswith("()")}
            done = max(done, cp - 1)
            for c, addition in forced[cp]:
                feats = {}
                for name, r in tree.items():
                    feats[name] = {
                        "forced": k[name],
                        "volume": int(r["volume"] or 0),
                        "methods": int(r["blocks"] or 0),
                        "sinew": int(r["internal_state"] or 0),
                        "calls": int(r["external_calls"] or 0),
                        "largest": round(float(r["largest_share"] or 0) * int(r["volume"] or 0)),
                        "raw_gini": float(r["gini"] or 0), "intcalls": int(r["internal_calls"] or 0),
                        "ties": ties[name], "members": len(members[name]), "fields": len(fields[name]),
                    }
                events.append({"chain": d, "cp": cp, "chosen": c, "feats": feats,
                               "born": c not in tree, "first_forced": c not in ever, "addition": addition})
            for c, _ in forced[cp]:
                k[c] += 1; ever.add(c)
    return events

def xs(f, keys):
    return [f[k] if k.startswith("raw_") else math.log1p(f[k]) for k in keys]

def fit(events, keys, iters=50):
    """Newton's method for the conditional logit; returns (b, loglik, se, n)."""
    ev = [e for e in events if not e["born"] and e["chosen"] in e["feats"]]
    p = len(keys); b = [0.0] * p
    def step(b):
        ll = 0.0; g = [0.0] * p; H = [[0.0] * p for _ in range(p)]
        gc = collections.defaultdict(lambda: [0.0] * p)
        for e in ev:
            X = {n: xs(f, keys) for n, f in e["feats"].items()}
            u = {n: sum(bi * xi for bi, xi in zip(b, x)) for n, x in X.items()}
            m = max(u.values()); z = sum(math.exp(v - m) for v in u.values())
            ll += u[e["chosen"]] - m - math.log(z)
            mean = [0.0] * p; second = [[0.0] * p for _ in range(p)]
            for n, x in X.items():
                w = math.exp(u[n] - m) / z
                for i in range(p):
                    mean[i] += w * x[i]
                    for j in range(p):
                        second[i][j] += w * x[i] * x[j]
            xc = X[e["chosen"]]
            for i in range(p):
                g[i] += xc[i] - mean[i]
                gc[e["chain"]][i] += xc[i] - mean[i]
                for j in range(p):
                    H[i][j] -= second[i][j] - mean[i] * mean[j]
        step.gc = gc
        return ll, g, H
    ll, g, H = step(b)
    for _ in range(iters):
        d = solve([[-h for h in row] for row in H], g)
        t = 1.0
        while True:
            nb = [bi + t * di for bi, di in zip(b, d)]
            nll, ng, nH = step(nb)
            if nll >= ll - 1e-9 or t < 1e-6:
                break
            t /= 2
        moved = max(abs(t * x) for x in d)
        b, ll, g, H = nb, nll, ng, nH
        if moved < 1e-7:
            break
    ll, g, H = step(b)
    Hi = inverse([[-h for h in row] for row in H])
    meat = [[sum(v[i] * v[j] for v in step.gc.values()) for j in range(p)] for i in range(p)]
    G = len(step.gc); adj = G / (G - 1) if G > 1 else 1.0
    cov = [[adj * sum(Hi[i][a] * meat[a][c] * Hi[c][j] for a in range(p) for c in range(p))
            for j in range(p)] for i in range(p)]
    fit.cov = cov
    return b, ll, [math.sqrt(max(cov[i][i], 0)) for i in range(p)], len(ev)

def solve(A, y):
    n = len(y); M = [row[:] + [y[i]] for i, row in enumerate(A)]
    for i in range(n):
        piv = max(range(i, n), key=lambda r: abs(M[r][i])); M[i], M[piv] = M[piv], M[i]
        for r in range(n):
            if r != i and M[i][i]:
                f = M[r][i] / M[i][i]
                M[r] = [a - f * c for a, c in zip(M[r], M[i])]
    return [M[i][n] / M[i][i] if M[i][i] else 0.0 for i in range(n)]

def inverse(A):
    n = len(A)
    return list(map(list, zip(*[solve(A, [1.0 if i == j else 0.0 for i in range(n)]) for j in range(n)])))

def null_ll(events):
    return sum(-math.log(len(e["feats"])) for e in events if not e["born"] and e["chosen"] in e["feats"])

MODELS = [("volume+forced", ["volume", "forced"]),
          ("volume+ties", ["volume", "ties"]), ("volume+members", ["volume", "members"]),
          ("volume+fields", ["volume", "fields"]),
          ("volume+forced+ties", ["volume", "forced", "ties"]),
          ("volume+forced+members", ["volume", "forced", "members"]),
          ("volume+forced+fields", ["volume", "forced", "fields"])]
OLD_MODELS = [("uniform", []), ("forced", ["forced"]), ("volume", ["volume"]), ("methods", ["methods"]),
          ("sinew", ["sinew"]), ("calls", ["calls"]), ("volume+forced", ["volume", "forced"]),
          ("sinew+forced", ["sinew", "forced"]), ("volume+sinew", ["volume", "sinew"]),
          ("volume+sinew+forced", ["volume", "sinew", "forced"])]

if __name__ == "__main__":
    for analysis in sys.argv[1:]:
        for arm in ("spring", "officefloor"):
            ev = load(analysis, arm)
            if not ev:
                continue
            n = len(ev); born = sum(e["born"] for e in ev); first = sum(e["first_forced"] for e in ev)
            unmatched = sum(1 for e in ev if not e["born"] and e["chosen"] not in e["feats"])
            print(f"== {analysis} {arm}: forced {n}, into a new class {born} ({100*born/n:.0f}%), "
                  f"into a never-forced class {first} ({100*first/n:.0f}%), unmatched {unmatched}")
            for name, keys in MODELS:
                if not keys:
                    print(f"   {name:22s} loglik {null_ll(ev):8.1f}")
                    continue
                b, ll, se, m = fit(ev, keys)
                aic = 2 * len(keys) - 2 * ll
                est = "  ".join(f"{k}={bi:.2f}±{1.96*s:.2f}" for k, bi, s in zip(keys, b, se))
                print(f"   {name:22s} loglik {ll:8.1f}  AIC {aic:7.1f}  {est}")
