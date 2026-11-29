import sys, collections
from nl import load
for a in sys.argv[1:]:
    for arm in ("spring", "officefloor"):
        ev = [e for e in load(a, arm) if not e["born"]]
        # 1. forced rate by the chosen class's sinew and mass (all new-line placements into existing classes)
        def band(v, cuts): return sum(v > c for c in cuts)
        rows = collections.defaultdict(lambda: [0, 0])
        for e in ev:
            f = e["feats"][e["chosen"]]
            k = ("sinew", band(f["members"], [0, 3, 8])); rows[k][0] += e["forced"]; rows[k][1] += 1
            k = ("mass", band(f["mass"], [0, 3, 8])); rows[k][0] += e["forced"]; rows[k][1] += 1
        lab = ["0", "1-3", "4-8", "9+"]
        s = lambda m: "  ".join(f"{lab[i]}: {100*rows[(m,i)][0]/rows[(m,i)][1]:3.0f}% (n={rows[(m,i)][1]})" if rows[(m,i)][1] else f"{lab[i]}: -" for i in range(4))
        print(f"== {a[10:]} {arm}\n   forced share by the class's sinew (members):  {s('sinew')}\n   forced share by the class's mass (placements): {s('mass')}")
        # 2. into a handler, by stage of the stream (additive problems)
        st = collections.defaultdict(lambda: [0, 0])
        for e in ev:
            if e["mutative"]: continue
            g = 0 if e["cp"] <= 5 else 1 if e["cp"] <= 15 else 2 if e["cp"] <= 30 else 3
            st[g][0] += e["into_handler"]; st[g][1] += 1
        names = ["cp1-5", "cp6-15", "cp16-30", "cp31+"]
        print("   additive new lines into a handler:  " + "  ".join(f"{names[g]}: {100*st[g][0]/max(st[g][1],1):3.0f}% (n={st[g][1]})" for g in range(4)))
