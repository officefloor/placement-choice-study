"""Exploratory check: replay each chain's real trees, but let the fitted model pick the class of each
forced placement; compare the concentration it produces with what was observed."""
import sys, math, random, collections
from fit import load, fit

def summary(chains):
    """chains: list of lists of chosen classes (in order). Mean effective classes, top-3 share,
    share into a never-forced class."""
    eff, top3, fresh = [], [], []
    for seq in chains:
        if len(seq) < 5:
            continue
        c = collections.Counter(seq); n = len(seq)
        eff.append(1 / sum((v / n) ** 2 for v in c.values()))
        top3.append(sum(v for _, v in c.most_common(3)) / n)
        seen = set(); f = 0
        for x in seq:
            f += x not in seen; seen.add(x)
        fresh.append(f / n)
    m = lambda xs: sum(xs) / len(xs)
    return m(eff), m(top3), m(fresh)

def simulate(events, bv, bk, rng):
    by = collections.defaultdict(list)
    for e in events:
        by[e["chain"]].append(e)
    out = []
    for chain, evs in by.items():
        k = collections.Counter(); seq = []; cp = None; pending = []
        for e in evs:
            if e["cp"] != cp:
                for c in pending:
                    k[c] += 1
                pending = []; cp = e["cp"]
            names = list(e["feats"])
            w = [math.exp(bv * math.log1p(e["feats"][n]["volume"]) + bk * math.log1p(k[n])) for n in names]
            c = rng.choices(names, weights=w)[0]
            seq.append(c); pending.append(c)
        out.append(seq)
    return out

if __name__ == "__main__":
    rng = random.Random(1)
    for analysis in sys.argv[1:]:
        for arm in ("spring", "officefloor"):
            ev = [e for e in load(analysis, arm) if not e["born"]]
            if len(ev) < 30:
                continue
            obs = collections.defaultdict(list)
            for e in ev:
                obs[e["chain"]].append(e["chosen"])
            (bv, bk), _, _, _ = fit(ev, ["volume", "forced"])
            rows = [("observed", summary(list(obs.values())))]
            for label, v, kk in (("model", bv, bk), ("model, no feedback", bv, 0.0),
                                 ("model, no size", 0.0, bk)):
                sims = [summary(simulate(ev, v, kk, rng)) for _ in range(100)]
                rows.append((label, tuple(sum(s[i] for s in sims) / len(sims) for i in range(3))))
            print(f"== {analysis} {arm}  (size exponent {bv:.2f}, feedback exponent {bk:.2f})")
            for label, (a, b, c) in rows:
                print(f"   {label:20s} effective classes {a:4.1f}   top-3 share {100*b:3.0f}%   into a never-forced class {100*c:3.0f}%")
