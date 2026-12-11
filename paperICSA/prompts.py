"""The second ICSA paper (paper2.tex): what each prompt did to each style (called by paperICSA.tables).

One row per condition and style. A condition is what the agent was told beyond the change request:
nothing (the plain request), the structural cost formula, a request to keep code cohesive, the cost
measured afterwards with a refactor asked for, or an AI reviewer of structure. The plain request was
run in several analyses, so its cells are ranges over them; the others are one analysis each.

Computes nothing new. Births are copied from results/model/<name>/point.json; the line counts from
results/freedom/summary.csv; the new classes no code calls and the request interceptors from table 5
(paperICSA.interceptors, in the same run).
"""

from __future__ import annotations

from placement_choice.paper import Paper

#: Data set -> its condition. A petclinic data set not named here was given the plain request.
CONDITIONS = {
    "petclinic-impact_gated-202609010045": "Cost formula in the prompt",
    "petclinic-cohesion-prompt-202609160027": "Asked to keep code cohesive",
    "petclinic-impact_gated-202609031757": "Cost measured after, refactor asked",
    "petclinic-reviewed-202609290948": "AI reviewer of structure",
}
PLAIN = "Plain request"
ORDER = (PLAIN, "Cost formula in the prompt", "Asked to keep code cohesive",
         "Cost measured after, refactor asked", "AI reviewer of structure")
STYLES = (("spring", "Spring"), ("officefloor", "OfficeFloor"))


def build(p: Paper, classes: dict[tuple, dict[str, int]]) -> None:
    from paperICSA import tables
    free = tables.freedom(p)
    pts = {n: p.json(n, "point.json") or {} for n in p.datasets}
    at = {n: i for i, n in enumerate(p.datasets)}

    def rng(values: list) -> str:
        lo_hi = tables.span(values).split("–")
        return lo_hi[0] if len(set(lo_hi)) == 1 else "–".join(lo_hi)

    def lines(measure: str, ds: list[str], arm: str) -> str:
        rows = free.get(measure) or []
        return rng([rows[at[n]].get(arm) for n in ds] if rows else [])

    header = ["Told", "Style", "Analyses", "Births", "Code into new classes", "Top-3 files' share of lines",
              "New classes no code calls", "Request interceptors", "Old methods opened", "Lines added"]
    rows = []
    for cond in ORDER:
        ds = [n for n in p.datasets if CONDITIONS.get(n, PLAIN) == cond]
        if not ds:
            continue
        for arm, label in STYLES:
            cl = [classes.get((n, arm)) for n in ds]
            cl = [c for c in cl if c]
            rows.append([cond, label, len(ds),
                         rng([pts[n].get(f"birth rate [{arm}]") for n in ds]),
                         lines("pos_new_class", ds, arm), lines("top3", ds, arm),
                         rng([c["uncalled"] / c["new"] for c in cl]),
                         f"{sum(c['interceptors'] for c in cl)} of {sum(c['new'] for c in cl)}" if cl else "–",
                         lines("methods_opened", ds, arm), lines("added", ds, arm)])
    p.table("table6_prompts", "Table 6. What each prompt did to each style (exploration)", header, rows,
            "One row per condition (what the agent was told beyond the change request) and style. Analyses: the "
            "analyses run under the condition; with more than one, a cell is the lowest to the highest of their "
            "values (the plain request: " + ", ".join(tables.short(n) for n in p.datasets
                                                      if CONDITIONS.get(n, PLAIN) == PLAIN) + "; one of them has 2 "
            "chains a style and one a stream of 20 requests: table1_data). Births: share of class choices of new "
            "lines that open a new class (results/model/<name>/point.json). Code into new classes: share of added "
            "code going into a new class; top-3 files' share of lines: share of all added lines in the 3 files "
            "that received most, wiring counted; old methods opened: existing methods opened per problem; lines "
            "added: per problem, Java and wiring (results/freedom/summary.csv: pos_new_class, top3, methods_opened, "
            "added). New classes no code calls: share of the new classes that no other Java file names in the "
            "commit that added them, so the wiring or the framework runs them; request interceptors: of the new "
            "classes, summed over the condition's analyses (table5_new_classes).")
    shown = [[r[0] if r[1] == "Spring" else "", *r[1:2], *r[3:]] for r in rows]
    p.tex("table6_prompts", ["Told", "Style", "Births", "Code into new classes", "Top-3 files' share",
                             "New classes no code calls", "Request interceptors", "Old methods opened",
                             "Lines added"], shown,
          ">{\\raggedright\\arraybackslash}p{0.23\\textwidth}l" + ">{\\raggedright\\arraybackslash}p{0.08\\textwidth}" * 7)
