import sys, os
MODE = os.environ.get("MODE", "addition")
from fit import load, fit
SIZE = ["volume", "methods"]; SHAPE = ["largest", "raw_gini", "calls", "intcalls"]
FULL = SIZE + SHAPE + ["forced", "members"]
GROUPS = {"size": SIZE, "shape": SHAPE, "feedback": ["forced"], "sinew": ["members"]}
for a in sys.argv[1:]:
    for arm in ("spring", "officefloor"):
        allev = [e for e in load(a, arm) if not e["born"]]
        ev = [e for e in allev if e["addition"] == (MODE == "addition")]
        if len(ev) < 25:
            print(f"== {a} {arm}: only {len(ev)} {MODE}s"); continue
        b, ll, se, n = fit(ev, FULL)
        est = "  ".join(f"{k.replace('raw_','')}={x:.2f}±{1.96*s:.2f}" for k, x, s in zip(FULL, b, se))
        drops = []
        for g, ks in GROUPS.items():
            _, ll2, _, _ = fit(ev, [k for k in FULL if k not in ks])
            drops.append(f"{g} {ll-ll2:5.1f}")
        alone = []
        for g, ks in GROUPS.items():
            _, ll3, _, _ = fit(ev, ks)
            alone.append(f"{g} {ll3:7.1f}")
        print(f"== {a} {arm} {MODE}s (n={n} of {len(allev)})\n   lost when dropped:  " + "   ".join(drops) +
              "\n   alone (loglik):     " + "   ".join(alone) + f"   all {ll:7.1f}\n   {est}")
