import sys, math, random, collections
from fit import load, fit
from sim import summary
from sim2 import add_here
def simulate(events, b, rng):
    bv, bk, bh, bc = b
    by = collections.defaultdict(list)
    for e in events: by[e["chain"]].append(e)
    out = []
    for chain, evs in by.items():
        k = collections.Counter(); here = collections.Counter(); seq = []; cp = None
        for e in evs:
            if e["cp"] != cp:
                k.update(here); here = collections.Counter(); cp = e["cp"]
            names = list(e["feats"])
            w = [math.exp(bv*math.log1p(e["feats"][n]["volume"]) + bk*math.log1p(k[n]) + bh*math.log1p(here[n]) + bc*math.log1p(e["feats"][n]["controller"])) for n in names]
            c = rng.choices(names, weights=w)[0]; seq.append(c); here[c] += 1
        out.append(seq)
    return out
rng = random.Random(1)
for analysis in sys.argv[1:]:
    ev = add_here([e for e in load(analysis, "spring") if not e["born"]])
    for e in ev:
        for n, f in e["feats"].items(): f["controller"] = int("Controller" in n)
    share = sum(e["feats"][e["chosen"]]["controller"] for e in ev) / len(ev)
    b, ll, se, _ = fit(ev, ["volume", "forced", "here", "controller"])
    _, ll0, _, _ = fit(ev, ["volume", "forced", "here"])
    obs = collections.defaultdict(list)
    for e in ev: obs[e["chain"]].append(e["chosen"])
    sims = [summary(simulate(ev, b, rng)) for _ in range(100)]
    s = tuple(sum(x[i] for x in sims)/len(sims) for i in range(3)); o = summary(list(obs.values()))
    print(f"== {analysis} spring: {100*share:.0f}% of forced placements into a *Controller; controller weight x{math.exp(b[3]*math.log(2)):.1f} "
          f"(size {b[0]:.2f}, feedback {b[1]:.2f}, same problem {b[2]:.2f}); loglik gain {ll-ll0:.0f}")
    for label, (a, t, c) in (("observed", o), ("model + controller", s)):
        print(f"   {label:20s} effective classes {a:4.1f}   top-3 share {100*t:3.0f}%   into a never-forced class {100*c:3.0f}%")
