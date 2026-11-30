"""Paper A's tables (PLAN.md §6, paper A), gathered from results/model/ only.

    python -m paperA.tables [--draft DATASET ...]

1. The data: per data set and arm, chains, class choices, births, forced.
2. The tests: H1, H3, H4 with their Holm verdicts (results/model/family-A).
3. The forms side by side: births, concentration, black holes, the loop, home, accretion, per arm.
4. The forms compared: the readings that set one form against the other (H2, S1, H4's count, accretion,
   logic births), with intervals.
5. Sinew's kinds: evolving classes and black holes as gas, single core, several cores, too early.
6. Births by kind and the method level (D4).
7. The model's parts per arm: birth, choice (core and extended), forcing; loop and horizon.
8. How much births explain (H8): the simulation, observed against the model and with births swapped.
9. The cost (H10): black holes' encapsulation and link weight against other evolving classes.
10. The extra forms (C1, C2, D1, and D's readings), Holm across Runs C and D (results/model/family-extra).
"""

from __future__ import annotations

import argparse

from placement_choice.model.data import arms_of
from placement_choice import registry
from placement_choice.paper import Paper, interval, point


def arms_for(name: str) -> list[str]:
    return arms_of(registry.dataset(registry.load(), name))


def build(p: Paper) -> None:
    ds = p.datasets
    # 1. the data
    rows = []
    for n in ds:
        counts = (p.manifest_extra(n).get("counts") or {})
        for a, c in counts.items():
            rows.append([n, a, c.get("clusters"), c.get("choices"), c.get("births"), c.get("forced")])
    p.table("table1_data", "Table 1. The data", ["Data set", "Form", "Chains", "Class choices", "Births", "Forced"], rows,
            "Source: each data set's results/model/<name>/manifest.json (counts).")

    # 2. the tests
    rows = [[r.get("dataset"), r["hypothesis"], r["what"], r["estimate"], interval(r), r["p"], r["reading"],
             r.get("holm")] for r in p.tested_rows()]
    p.table("table2_tests", "Table 2. The tests (paper A: H1, H3, H4; Holm over three)",
            ["Data set", "", "What", "Estimate", "95% interval", "p", "Reading", "Holm"], rows,
            "Source: results/model/family-A/family.json (each data set's hypotheses.json in a draft). H3's equivalence "
            "row gives the 90% interval of the slope ratio against the band (D7).")

    # 3. the forms side by side
    measures = [("birth rate", "births per class choice"), ("top-3 share", "top-3 share of class choices"),
                ("effective classes", "effective classes"), ("black-hole volume share", "black-hole volume share (H4)"),
                ("evolving classes past the horizon", "evolving classes past the horizon"),
                ("receiving classes past the horizon", "receiving classes past the horizon"),
                ("largest black hole's share", "largest black hole's share"),
                ("new lines swallowed", "new lines into classes past the horizon"),
                ("sinew slope", "sinew slope of forcing (H3)"), ("loop gain forced − chosen", "loop: forced minus chosen (H7)"),
                ("home by line", "mutative code home, by line (H5)"), ("home by label", "mutative code home, by label (H5)"),
                ("accretion after birth", "accretion after birth (H8)"), ("new positions per problem", "new positions per problem (S1)")]
    for n in ds:
        pt = point(p, n)
        arms = arms_for(n)
        rows = [[label] + [pt.get(f"{k} [{a}]") for a in arms] for k, label in measures]
        rows.append(["horizon (sinew, one for every form)"] + [pt.get("horizon")] * len(arms))
        p.table(f"table3_forms_{n}", f"Table 3. The forms side by side: {n}", ["Measure"] + arms, rows,
                f"Source: results/model/{n}/point.json (point estimates; intervals in Table 4 and hypotheses.json).")

    # 4. the forms compared
    for n in ds:
        rows = [[r["hypothesis"], r["what"], r["estimate"], interval(r), r["reading"], r.get("note", "")]
                for r in p.rows(n, lambda r: r["family"] in ("reading", "secondary") and "[" not in r["what"]
                                and (" over " in r["what"] or " minus " in r["what"]))]
        p.table(f"table4_compared_{n}", f"Table 4. The forms compared (readings): {n}",
                ["", "What", "Estimate", "95% interval", "Reading", "Note"], rows,
                f"Source: results/model/{n}/hypotheses.json.")

    # 5. sinew's kinds
    for n in ds:
        pt = point(p, n)
        arms = arms_for(n)
        rows = [[f"evolving classes: {k}"] + [pt.get(f"evolving classes {k} [{a}]") for a in arms]
                for k in ("single", "several", "gas", "early")]
        rows += [[f"black holes: {k}"] + [pt.get(f"black holes {k} [{a}]") for a in arms] for k in ("single", "several", "gas")]
        p.table(f"table5_sinew_kinds_{n}", f"Table 5. Sinew's kinds at the end: {n}", ["Share"] + arms, rows,
                "Single core: one group of members the changes lean on; several: two or more groups that avoid each "
                f"other (two masses in one space); gas: no member re-used beyond chance. Source: results/model/{n}/point.json.")

    # 6. births by kind and the method level
    for n in ds:
        pt = point(p, n)
        arms = arms_for(n)
        keys = ["logic births per class choice", "data-only births per class choice", "big-planet births share",
                "new lines into new methods", "method-level top-3 share"]
        p.table(f"table6_births_methods_{n}", f"Table 6. Births by kind, and the method level (D4): {n}",
                ["Measure"] + arms, [[k] + [pt.get(f"{k} [{a}]") for a in arms] for k in keys],
                f"Provisional lines (to freeze before the tag): see REPORT.md. Source: results/model/{n}/point.json.")

    # 7. the model's parts
    for n in ds:
        fits = p.json(n, "fits.json") or {}
        rows = []
        for a, f in fits.items():
            for part in ("birth", "choice", "choice, extended", "forcing"):
                for t in f.get(part) or []:
                    rows.append([a, part, t["term"], t["estimate"], f"{t['lo']:.2f} to {t['hi']:.2f}"
                                 if t.get("lo") is not None else "–"])
            lp = f.get("loop") or {}
            rows.append([a, "loop", "sinew gained, forced", lp.get("gain_forced"), "–"])
            rows.append([a, "loop", "sinew gained, chosen", lp.get("gain_chosen"), "–"])
            rows.append([a, "horizon", "sinew at half forced (this form alone)", f.get("horizon"), "–"])
        p.table(f"table7_parts_{n}", f"Table 7. The model's parts: {n}", ["Form", "Part", "Term", "Estimate", "95% interval"],
                rows, f"Model-based intervals (cluster-robust, t on chains − 1). Source: results/model/{n}/fits.json.")

    # 8. how much births explain (H8)
    for n in ds:
        sim = p.json(n, "simulation.json") or {}
        rows = []
        for a, res in sim.items():
            for run, v in res.items():
                if run in ("horizon", "birth"):
                    continue
                g = lambda m: (v[m]["mean"] if isinstance(v[m], dict) else v[m])
                rows.append([a, run, g("effective"), g("top3"), g("births"), g("forced")])
        rows += [[r["what"], "", r["estimate"], "", "", ""] for r in p.rows(n, lambda r: r["hypothesis"] == "H8")]
        p.table(f"table8_births_explain_{n}", f"Table 8. How much births explain (H8): {n}",
                ["Form", "Run", "Effective classes", "Top-3 share", "New classes", "Forced"], rows,
                f"Simulated means over the replays (their 95% ranges in simulation.json). Source: results/model/{n}/"
                "simulation.json and hypotheses.json.")

    # 9. the cost
    for n in ds:
        rows = [[r["what"], r["estimate"], interval(r), r["reading"]] for r in p.rows(n, lambda r: r["hypothesis"] == "H10")]
        p.table(f"table9_cost_{n}", f"Table 9. The cost (H10): {n}", ["What", "Estimate", "95% interval", "Reading"], rows,
                f"Source: results/model/{n}/hypotheses.json.")

    # 10. the extra forms
    if not p.draft:
        rows = [[r.get("dataset"), r["hypothesis"], r["what"], r["estimate"], interval(r), r["p"], r.get("holm")]
                for r in p.tested_rows("extra forms", "extra")]
        p.table("table10_extra_forms", "Table 10. The extra forms (C1, C2, D1; Holm across Runs C and D)",
                ["Data set", "", "What", "Estimate", "95% interval", "p", "Holm"], rows,
                "Source: results/model/family-extra/family.json; D's readings in each run's hypotheses.json. Empty until "
                "Runs C and D are added to runs.yaml (papers: extra).")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--draft", nargs="+", help="build from these exploration data sets, marked as a draft")
    a = ap.parse_args()
    p = Paper("A", a.draft)
    build(p)
    from paperA import figures
    figures.build(p)
    p.finish("python -m paperA.tables" + (" --draft " + " ".join(a.draft) if a.draft else ""))


if __name__ == "__main__":
    main()
