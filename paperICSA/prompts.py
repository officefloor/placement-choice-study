"""The second ICSA paper (paper2.tex): what each prompt did to each style (called by paperICSA.tables).

One row per condition and style. A condition is what the agent was told beyond the change request:
nothing (the plain request), the structural cost formula, a request to keep code cohesive, the cost
measured afterwards with a refactor asked for, or an AI reviewer of structure. The plain request was
run in several analyses, so its cells are ranges over them; the others are one analysis each.

Computes nothing new. Births are copied from results/model/<name>/point.json; the line counts from
results/freedom/summary.csv; the new classes no code calls and the request interceptors from table 5
(paperICSA.interceptors, in the same run). The pull of mass is the fitted weight on mass in the choice
among existing classes (results/model/<name>/fits.json).

Table 7 sets each condition's pull of mass against the plain request's, per style: the condition's
weight minus the weight of each plain-request analysis with chains enough for an interval, with the
difference's interval (tables.weight_gap: a reading of two fits already made). Table 6 carries its
count: in how many of those plain-request analyses the whole interval lies below zero. The
conditions were separate runs, on Claude Code versions that differ (table 1), so a difference
between conditions is weaker evidence than one between the styles within a condition.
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
FORMULA = "Cost formula in the prompt"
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

    # table 7: each condition's pull of mass against each plain-request analysis's, per style
    base = [n for n in p.datasets if CONDITIONS.get(n, PLAIN) == PLAIN and tables.chains(p, n) >= tables.MIN_CHAINS]
    below: dict[tuple, str] = {}
    gaps = []
    for cond in ORDER[1:]:
        for n in (n for n in p.datasets if CONDITIONS.get(n) == cond):
            for arm, label in STYLES:
                own = tables.mass(p, n, arm)
                ds_gaps = [tables.weight_gap(own, tables.mass(p, b, arm)) for b in base]
                read = [g for g in ds_gaps if g]
                below[(cond, arm)] = f"{sum(1 for g in read if g['hi'] < 0)} of {len(read)}" if read else "–"
                gaps.append([cond, label, tables.with_interval(own)] + [tables.with_interval(g) for g in ds_gaps]
                            + [below[(cond, arm)], f"{sum(1 for g in read if g['lo'] > 0)} of {len(read)}" if read else "–"])
    p.table("table7_mass_by_condition", "Table 7. The pull of mass under each condition against the plain "
            "request's (exploration)",
            ["Told", "Style", "Pull of mass"] + [f"less {tables.short(b)}" for b in base] + ["Below in", "Above in"],
            gaps,
            "Pull of mass: the weight on log mass in the choice among existing classes, with size, home, sinew, "
            "labelled home and problem relevance in the model, and its 95% cluster-robust interval "
            "(results/model/<name>/fits.json: choice, extended). Each further column: that weight minus the same "
            "style's weight in one plain-request analysis, with a 95% interval from the two standard errors and "
            "the wider of the two fits' critical values (the analyses are separate runs; a reading of two fits "
            "already made, not a new fit). The plain-request analyses are those with at least "
            f"{tables.MIN_CHAINS} chains a style ({tables.short(base[1]) if len(base) > 1 else '–'} is the stream of "
            "20 requests: table1_data). Below in, above in: the plain-request analyses whose whole interval lies "
            "below, or above, zero. The conditions were run at different times on Claude Code versions that "
            "differ (table1_data), so a difference between conditions is weaker evidence than one between the "
            "styles within a condition (table2_holds).")

    # the columns tell the story in order: the two measures of the choice (births, the pull of mass), then
    # what the code became (where the lines went, who runs the new classes), then the further effects
    header = ["Told", "Style", "Analyses", "Births", "Pull of mass", "... below the plain request's in",
              "Code into new classes", "Top-3 files' share of lines",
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
                         rng([tables.mass(p, n, arm).get("estimate") for n in ds
                              if tables.chains(p, n) >= tables.MIN_CHAINS]),  # a fitted weight needs its chains
                         below.get((cond, arm), "–"),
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
            "classes, summed over the condition's analyses (table5_new_classes). Pull of mass: the weight on log "
            "mass in the choice among existing classes (results/model/<name>/fits.json: choice, extended; above 1, "
            "a class chosen twice as often is more than twice as likely to be chosen again; over the analyses with "
            f"at least {tables.MIN_CHAINS} chains a style, as a weight fitted on fewer says nothing); below the plain "
            "request's in: the plain-request analyses with chains enough for an interval in which the whole "
            "interval of the condition's weight less the plain request's lies below zero (each difference: "
            "table7_mass_by_condition). The LaTeX fragment leaves out code into new classes, which the text "
            "gives in words, and the count against the plain request's, which the paper does not use (the "
            "conditions were separate runs: table7_mass_by_condition).")
    shown = [[r[0] if r[1] == "Spring" else "", r[1], r[3], r[4], *r[7:]] for r in rows]
    # each column as narrow as its widest cell, so the space between the groups is wider than the space in one
    col = lambda w: f">{{\\raggedright\\arraybackslash}}p{{{w}\\textwidth}}"
    GAP = "@{\\hspace{3em}}"
    p.tex("table6_prompts", ["Told", "Style", "Births", "Pull of mass", "Top-3 files' share",
                             "New classes no code calls", "Request interceptors", "Old methods opened",
                             "Lines added"], shown,
          # white space between the groups: told and style, the two measures, what the code became, the effects
          col(0.15) + "l" + GAP + col(0.07) * 2 + GAP + col(0.07) * 2 + col(0.085) + GAP + col(0.065) + col(0.085),
          group=len(tables.FORMS))  # a condition's two styles together, the space between conditions
