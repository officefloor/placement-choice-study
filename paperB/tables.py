"""Paper B's tables (PLAN.md §6, paper B: forces, not shape), gathered from results/model/ only.

    python -m paperB.tables [--draft DATASET ...]

1. The data: per data set, repositories (or chains), class choices, births, forced.
2. The tests: S2 (on the open-source confirming sample and ui-primary) and H12, Holm across them
   (results/model/family-B).
3. Where code goes: the held-out log probability per choice of every model (the forces, size alone,
   each shape and quality metric, all metrics, forces with metrics, forces with shape, blind guessing).
4. Which classes cross the horizon: the AUC of every score.
5. The readings: H9 (shape beside the forces), H11/H13 (sinew forces in people's and agents' code),
   S3 (forces first, and size), H12 against size alone, the loop and the cost.
6. Sinew's kinds in people's and agents' code.
7. The core model per data set (choice and forcing).
"""

from __future__ import annotations

import argparse

from placement_choice.paper import Paper, interval, point


def build(p: Paper) -> None:
    ds = p.datasets
    rows = []
    for n in ds:
        for a, c in (p.manifest_extra(n).get("counts") or {}).items():
            rows.append([n, a, c.get("clusters"), c.get("choices"), c.get("births"), c.get("forced")])
    p.table("table1_data", "Table 1. The data", ["Data set", "Arm", "Repositories or chains", "Class choices", "Births",
                                                 "Forced"], rows, "Source: results/model/<name>/manifest.json (counts).")

    rows = [[r.get("dataset"), r["hypothesis"], r["what"], r["estimate"], interval(r), r["p"], r["reading"], r.get("holm")]
            for r in p.tested_rows()]
    p.table("table2_tests", "Table 2. The tests (paper B: S2, H12; Holm across data sets)",
            ["Data set", "", "What", "Estimate", "95% interval", "p", "Reading", "Holm"], rows,
            "Source: results/model/family-B/family.json (each data set's hypotheses.json in a draft).")

    for n in ds:
        fc = p.json(n, "forecast.json") or {}
        models = sorted({k for v in fc.values() for k in (v.get("where") or {}) if k != "n_choices"})
        arms = list(fc)
        rows = [[m] + [(fc[a]["where"] or {}).get(m) for a in arms] for m in models]
        rows.append(["held-out choices"] + [(fc[a]["where"] or {}).get("n_choices") for a in arms])
        rows.append(["best metric (fixed before resampling)"] + [fc[a].get("best metric (where)") for a in arms])
        p.table(f"table3_where_{n}", f"Table 3. Where held-out code goes: {n}", ["Model"] + arms,
                sorted(rows[:-2], key=lambda r: -(r[1] if isinstance(r[1], float) else -1e9)) + rows[-2:],
                "Mean log probability per held-out choice, higher is better; every model fitted on the first 60% of each "
                "chain or history (D8); the forces leave size out (D1); uniform is blind guessing. "
                f"Source: results/model/{n}/forecast.json.")

        rows = []
        for a in arms:
            cr = fc[a].get("crossing") or {}
            if "note" in cr:
                rows.append([a, cr["note"], None, None])
                continue
            for k, v in sorted(((k, v) for k, v in cr.items() if isinstance(v, float) and k != "horizon"),
                               key=lambda kv: -kv[1]):
                rows.append([a, k, v, f"{cr.get('crossing')} of {cr.get('classes')} crossed"])
        p.table(f"table4_crossing_{n}", f"Table 4. Which classes cross the horizon: {n}",
                ["Arm", "Score", "AUC", "Classes"], rows,
                "Classes evolving at the split and below the horizon there; AUC 0.5 is a coin flip. The forces' score is "
                f"the share of simulated futures that cross. Source: results/model/{n}/forecast.json.")

        rows = [[r["hypothesis"], r["what"], r["estimate"], interval(r), r["reading"], r.get("note", "")]
                for r in p.rows(n, lambda r: r["hypothesis"] in ("H9", "H11/H13", "S3", "H12", "H7", "H10")
                                and r["family"] != "paper B")]
        p.table(f"table5_readings_{n}", f"Table 5. The readings: {n}", ["", "What", "Estimate", "95% interval", "Reading", "Note"],
                rows, f"Source: results/model/{n}/hypotheses.json.")

        pt = point(p, n)
        arms_k = sorted({k.rsplit("[", 1)[1].rstrip("]") for k in pt if k.startswith("evolving classes single [")})
        rows = [[f"evolving classes: {k}"] + [pt.get(f"evolving classes {k} [{a}]") for a in arms_k]
                for k in ("single", "several", "gas", "early")]
        rows += [[f"black holes: {k}"] + [pt.get(f"black holes {k} [{a}]") for a in arms_k] for k in ("single", "several", "gas")]
        p.table(f"table6_sinew_kinds_{n}", f"Table 6. Sinew's kinds at the end: {n}", ["Share"] + arms_k, rows,
                f"Source: results/model/{n}/point.json.")

        fits = p.json(n, "fits.json") or {}
        rows = [[a, part, t["term"], t["estimate"], f"{t['lo']:.2f} to {t['hi']:.2f}" if t.get("lo") is not None else "–"]
                for a, f in fits.items() for part in ("choice", "forcing") for t in (f.get(part) or [])]
        p.table(f"table7_core_model_{n}", f"Table 7. The core model: {n}", ["Arm", "Part", "Term", "Estimate", "95% interval"],
                rows, f"Source: results/model/{n}/fits.json.")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--draft", nargs="+", help="build from these exploration data sets, marked as a draft")
    a = ap.parse_args()
    p = Paper("B", a.draft)
    build(p)
    from paperB import figures
    figures.build(p)
    p.finish("python -m paperB.tables" + (" --draft " + " ".join(a.draft) if a.draft else ""))


if __name__ == "__main__":
    main()
