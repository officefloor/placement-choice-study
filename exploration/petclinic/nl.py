"""Exploratory: where new lines go. A choice is one class receiving new lines in one checkpoint
(new lines only: no line of the host changed or removed, not a re-placement). Candidates: the
classes in the tree before the checkpoint (containers.csv). Split by the problem's own label
(additive or mutative). Terms: size, shape stand-ins, handler (the class holds an endpoint handler),
mass (earlier new-line placements into the class), sinew (distinct members of the class bound by the
code added to it before), home (mutative only: the class holds code of the problem it mutates).
Time: handler and sinew get separate weights in the first and second half of the stream."""
import csv, glob, math, os, sys, collections
from fit import fit, simple
csv.field_size_limit(10**9)
R = os.path.expanduser("~/placement-gravity-study/results/measure")
SNAP = os.path.dirname(os.path.abspath(__file__))

def load(analysis, arm):
    ev = []; stats = collections.Counter()
    for d in sorted(glob.glob(f"{R}/{analysis}/{arm}-*")):
        name = os.path.basename(d)
        adds = {int(r["cp"]): r for r in csv.DictReader(open(d + "/additions.csv"))}
        if not adds or "handler_names" not in next(iter(adds.values())):
            continue
        hosts = list(csv.DictReader(open(f"{SNAP}/{analysis}/{name}/hosts.csv")))
        cont = collections.defaultdict(dict)
        for r in csv.DictReader(open(f"{SNAP}/{analysis}/{name}/containers.csv")):
            if r["kind"] == "class":
                cont[int(r["cp"])][r["container"]] = r
        last = max(adds)
        by_cp = collections.defaultdict(list)
        for h in hosts:
            if h["replacement"] == "True" or int(h["added"] or 0) <= 0:
                continue
            by_cp[int(h["cp"])].append(h)
        mass = collections.Counter(); members = collections.defaultdict(set)
        placed_by = collections.defaultdict(collections.Counter)   # cp -> class -> host rows
        for cp in sorted(by_cp):
            a = adds.get(cp, {})
            mutative = a.get("mutative") == "True"
            mutates = [int(x) for x in (a.get("mutates") or "").split()]
            handlers = set((a.get("handler_names") or "").split())
            tree = cont.get(cp, {})
            home = collections.Counter()
            for m in mutates:
                home.update(placed_by[m])
            chosen = collections.Counter(); forced = {}
            for h in by_cp[cp]:
                new_only = int(h["edits"] or 0) == 0 and int(h["removed"] or 0) == 0
                t = simple(h["type"])
                if new_only:
                    chosen[t] += 1
                    forced[t] = forced.get(t, False) or h.get("choice_class") == "0"
            late = cp > last / 2
            for c in chosen:
                feats = {}
                for n, r in tree.items():
                    f = {"volume": int(r["volume"] or 0), "methods": int(r["blocks"] or 0),
                         "largest": round(float(r["largest_share"] or 0) * int(r["volume"] or 0)),
                         "raw_gini": float(r["gini"] or 0), "calls": int(r["external_calls"] or 0),
                         "intcalls": int(r["internal_calls"] or 0),
                         "mass": mass[n], "members": len(members[n]), "home": home[n],
                         "raw_handler": 1.0 if n in handlers else 0.0}
                    f["raw_handler_early"] = 0.0 if late else f["raw_handler"]
                    f["raw_handler_late"] = f["raw_handler"] if late else 0.0
                    f["members_early"] = 0 if late else f["members"]
                    f["members_late"] = f["members"] if late else 0
                    feats[n] = f
                ev.append({"chain": d, "cp": cp, "chosen": c, "feats": feats, "born": c not in tree,
                           "mutative": mutative, "forced": forced[c], "late": late,
                           "into_handler": c in handlers, "into_home": home[c] > 0, "mutates": mutates})
            gained = collections.defaultdict(set)
            for h in by_cp[cp]:
                gained[simple(h["type"])] |= set((h.get("binding_class_values") or "").split())
            for e in ev[len(ev) - len(chosen):]:
                e["dsinew"] = len(gained[e["chosen"]] - members[e["chosen"]])
            for h in by_cp[cp]:
                t = simple(h["type"]); mass[t] += 0
                placed_by[cp][t] += 1
                members[t] |= set((h.get("binding_class_values") or "").split())
            for c in chosen:
                mass[c] += 1
    return ev

SIZE = ["volume", "methods"]; SHAPE = ["largest", "raw_gini", "calls", "intcalls"]
MODELS = {
    "additive": SIZE + SHAPE + ["raw_handler_early", "raw_handler_late", "mass", "members_early", "members_late"],
    "mutative": SIZE + SHAPE + ["raw_handler", "mass", "members", "home"],
}

if __name__ == "__main__":
    for a in sys.argv[1:]:
        for arm in ("spring", "officefloor"):
            ev = load(a, arm)
            if not ev:
                print(f"== {a} {arm}: no handler data"); continue
            for kind in ("additive", "mutative"):
                e = [x for x in ev if x["mutative"] == (kind == "mutative")]
                n = len(e); born = sum(x["born"] for x in e)
                inh = sum(x["into_handler"] for x in e if not x["born"])
                home = sum(x["into_home"] for x in e if not x["born"])
                fe = [x for x in e if not x["late"]]; fl = [x for x in e if x["late"]]
                fr = lambda xs: 100 * sum(x["forced"] for x in xs) / max(len(xs), 1)
                keys = MODELS[kind]
                b, ll, se, m = fit(e, keys)
                print(f"== {a} {arm} {kind}: {n} class choices, new class {100*born/max(n,1):.0f}%, "
                      f"into a handler {100*inh/max(n-born,1):.0f}%" + (f", into the mutated problem's home {100*home/max(n-born,1):.0f}%" if kind == "mutative" else "")
                      + f"; forced {fr(fe):.0f}% first half, {fr(fl):.0f}% second half")
                print("   " + "  ".join(f"{k.replace('raw_','')}={x:.2f}±{1.96*s:.2f}" for k, x, s in zip(keys, b, se)))
