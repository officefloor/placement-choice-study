"""Simulate the whole system per chain: births, part 1 (where), part 2 (forced), the sinew loop.
Only features the simulation itself evolves: the class's size and handler role at the chain's start,
mass, sinew, home. Each chain replays its real sequence of checkpoints, problem kinds and number of
class choices per checkpoint."""
import sys, math, random, collections
from nl import load
from fit import fit
from loop import logit

def prep(ev):
    by = collections.defaultdict(list)
    for e in ev: by[e["chain"]].append(e)
    start = {}
    for ch, es in by.items():
        f0 = es[0]["feats"]
        start[ch] = {n: (math.log1p(f["volume"]), f["raw_handler"]) for n, f in f0.items()}
        for e in es:
            for n, f in e["feats"].items():
                v, h = start[ch].get(n, (0.0, 0.0))
                f["vol0"] = math.exp(v) - 1; f["raw_h0"] = h
                f["home"] = f["home"] if e["mutative"] else 0
    return by, start

def summary(seqs, forced, sinew_end, half):
    eff, top3, born, frc, past = [], [], [], [], []
    for ch in seqs:
        seq = seqs[ch]; c = collections.Counter(x for x, _ in seq); n = len(seq)
        eff.append(1 / sum((v / n) ** 2 for v in c.values()))
        top3.append(sum(v for _, v in c.most_common(3)) / n)
        born.append(sum(b for _, b in seq) / n)
        frc.append(sum(forced[ch]) / max(len(forced[ch]), 1))
        past.append(sum(1 for v in sinew_end[ch].values() if v >= half))
    m = lambda x: sum(x) / len(x)
    return m(eff), m(top3), m(born), m(frc), m(past)

def fit_all(ev, loop_on):
    k1 = ["vol0", "raw_h0", "mass", "home"] + (["members"] if loop_on else [])
    b1, *_ = fit(ev, k1)
    rows = []; gain = {True: [], False: []}
    for e in ev:
        if e["born"]: continue
        f = e["feats"][e["chosen"]]
        x = {"one": 1.0, "sinew": math.log1p(f["members"]) if loop_on else 0.0, "mass": math.log1p(f["mass"]),
             "size": math.log1p(f["vol0"]), "mutative": float(e["mutative"]), "late": float(e["late"])}
        rows.append((1 if e["forced"] else 0, x, e["chain"])); gain[e["forced"]].append(e["dsinew"])
    keys = ["one", "sinew", "mass", "size", "mutative", "late"] if loop_on else ["one", "mass", "size", "mutative", "late"]
    b2, _, _ = logit(rows, keys)
    alpha = {k: sum(e["born"] for e in ev if e["mutative"] == k) / max(sum(1 for e in ev if e["mutative"] == k), 1) for k in (False, True)}
    if not loop_on:
        allg = gain[True] + gain[False]; gain = {True: allg, False: allg}
    return dict(k1=k1, b1=b1, keys=keys, b2=dict(zip(keys, b2)), alpha=alpha, gain=gain)

def simulate(by, start, M, rng, alpha=None):
    alpha = alpha or M["alpha"]; seqs, forced, sinew_end = {}, {}, {}
    for ch, es in by.items():
        cls = {n: {"vol0": math.exp(v) - 1, "raw_h0": h, "mass": 0, "members": 0} for n, (v, h) in start[ch].items()}
        placed_by = collections.defaultdict(collections.Counter); seq = []; fl = []; nb = 0
        cps = collections.OrderedDict()
        for e in es: cps.setdefault(e["cp"], []).append(e)
        for cp, group in cps.items():
            home = collections.Counter()
            for m in group[0]["mutates"]: home.update(placed_by[m])
            taken = set(); updates = []
            for e in group:
                if rng.random() < alpha[e["mutative"]]:
                    nb += 1; c = f"new{nb}"; cls[c] = {"vol0": 0, "raw_h0": 0.0, "mass": 0, "members": 0}; born = True
                else:
                    names = [n for n in cls if n not in taken]
                    w = []
                    for n in names:
                        f = dict(cls[n]); f["home"] = home[n] if e["mutative"] else 0
                        z = sum(b * (f[k] if k.startswith("raw_") else math.log1p(f[k])) for k, b in zip(M["k1"], M["b1"]))
                        w.append(z)
                    mx = max(w); w = [math.exp(z - mx) for z in w]
                    c = rng.choices(names, weights=w)[0]; born = False
                taken.add(c); seq.append((c, born))
                if not born:
                    f = cls[c]; b = M["b2"]
                    z = b["one"] + b.get("sinew", 0) * math.log1p(f["members"]) + b["mass"] * math.log1p(f["mass"]) \
                        + b["size"] * math.log1p(f["vol0"]) + b["mutative"] * e["mutative"] + b["late"] * e["late"]
                    fo = rng.random() < 1 / (1 + math.exp(-z))
                else:
                    fo = False
                fl.append(fo); updates.append((c, rng.choice(M["gain"][fo])))
            for c, g in updates:
                cls[c]["mass"] += 1; cls[c]["members"] += g; placed_by[cp][c] += 1
        seqs[ch] = seq; forced[ch] = fl; sinew_end[ch] = {n: v["members"] for n, v in cls.items() if v["mass"] > 0}
    return seqs, forced, sinew_end

def observed(by):
    seqs, forced, sinew_end = {}, {}, {}
    for ch, es in by.items():
        seqs[ch] = [(e["chosen"], e["born"]) for e in es]; forced[ch] = [e["forced"] for e in es]
        s = {}
        for e in es:
            if not e["born"]: s[e["chosen"]] = e["feats"][e["chosen"]]["members"] + e["dsinew"]
        sinew_end[ch] = s
    return seqs, forced, sinew_end

HALF = 6.0   # sinew at which half are forced, petclinic's middle (3 to 9)
if __name__ == "__main__":
    rng = random.Random(7); N = 30
    for a in sys.argv[1:]:
        data = {}
        for arm in ("spring", "officefloor"):
            ev = load(a, arm); by, start = prep(ev)
            data[arm] = (ev, by, start, fit_all(ev, True), fit_all(ev, False))
        for arm, other in (("spring", "officefloor"), ("officefloor", "spring")):
            ev, by, start, M, M0 = data[arm]
            rows = [("observed", summary(*observed(by), HALF))]
            for label, MM, al in (("model", M, None), ("model, no sinew loop", M0, None),
                                  (f"model, {other}'s birth rate", M, data[other][3]["alpha"])):
                sims = [summary(*simulate(by, start, MM, rng, al), HALF) for _ in range(N)]
                rows.append((label, tuple(sum(s[i] for s in sims) / N for i in range(5))))
            print(f"== {a} {arm}  (birth rate additive {100*M['alpha'][False]:.0f}%, mutative {100*M['alpha'][True]:.0f}%)")
            for label, (e_, t, b, f, p) in rows:
                print(f"   {label:30s} effective classes {e_:5.1f}  top-3 {100*t:3.0f}%  new classes {100*b:3.0f}%  forced {100*f:3.0f}%  classes past sinew {HALF:.0f}: {p:4.1f} per chain")
