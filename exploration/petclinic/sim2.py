"""Adds 'same problem': forced placements already made into the class at this checkpoint."""
import sys, math, random, collections
from fit import load, fit
from sim import summary

def add_here(events):
    here = collections.Counter(); key = None
    for e in events:
        if (e["chain"], e["cp"]) != key:
            here = collections.Counter(); key = (e["chain"], e["cp"])
        for n, f in e["feats"].items():
            f["here"] = here[n]
        here[e["chosen"]] += 1
    return events

def simulate(events, b, rng):
    bv, bk, bh = b
    by = collections.defaultdict(list)
    for e in events:
        by[e["chain"]].append(e)
    out = []
    for chain, evs in by.items():
        k = collections.Counter(); here = collections.Counter(); seq = []; cp = None
        for e in evs:
            if e["cp"] != cp:
                k.update(here); here = collections.Counter(); cp = e["cp"]
            names = list(e["feats"])
            w = [math.exp(bv * math.log1p(e["feats"][n]["volume"]) + bk * math.log1p(k[n]) + bh * math.log1p(here[n])) for n in names]
            c = rng.choices(names, weights=w)[0]
            seq.append(c); here[c] += 1
        out.append(seq)
    return out

if __name__ == "__main__":
  rng = random.Random(1)
  for analysis in sys.argv[1:]:
      for arm in ("spring", "officefloor"):
          ev = add_here([e for e in load(analysis, arm) if not e["born"]])
          obs = collections.defaultdict(list)
          for e in ev: obs[e["chain"]].append(e["chosen"])
          b, ll, se, n = fit(ev, ["volume", "forced", "here"])
          _, ll2, _, _ = fit(ev, ["volume", "forced"])
          per = collections.Counter((e["chain"], e["cp"]) for e in ev)
          print(f"== {analysis} {arm}: forced placements per problem (mean) {sum(per.values())/len(per):.1f};"
                f" size {b[0]:.2f}±{1.96*se[0]:.2f}, feedback {b[1]:.2f}±{1.96*se[1]:.2f}, same problem {b[2]:.2f}±{1.96*se[2]:.2f};"
                f" loglik gain {ll-ll2:.0f}")
          o = summary(list(obs.values()))
          sims = [summary(simulate(ev, b, rng)) for _ in range(100)]
          s = tuple(sum(x[i] for x in sims) / len(sims) for i in range(3))
          for label, (a, t, c) in (("observed", o), ("model + same problem", s)):
              print(f"   {label:22s} effective classes {a:4.1f}   top-3 share {100*t:3.0f}%   into a never-forced class {100*c:3.0f}%")
