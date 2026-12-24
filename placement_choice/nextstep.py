"""What to run next. Every step script ends by calling this, so the steps lead from one to the next.

    python -m placement_choice.nextstep STEP          # the command(s) after STEP
    python -m placement_choice.nextstep names WHAT    # data set names a step reads by default

WHAT: petclinic (the petclinic chain data sets), petclinic-20 / petclinic-60 (one stream's),
histories-dry (the development sample), histories (phase 2), paper-a, paper-b.
"""

from __future__ import annotations

import sys

from . import paths, registry

STEPS = {
    "01": ("step01_setup.sh", "the environment: Python, the pinned tools, R"),
    "02": ("step02_selftest.sh", "phase 0: tests, the lock, parameter recovery, the R cross-check"),
    "03": ("step03_pin_chains.sh", "phase 1: pin the petclinic chains at the predecessor's heads"),
    "04": ("step04_measure_chains.sh", "phase 1: measure every chain and read its agent sessions (hours: one heavy job)"),
    "05": ("step05_relevance.sh", "phase 1: the relevance judge (D5; claude -p)"),
    "06": ("step06_model.sh", "phase 1: the model, the hypotheses, simulation, forecasts"),
    "07": ("step07_phase1_report.sh", "phase 1: the exploration beside the pipeline; brief for lab note 1"),
    "08": ("step08_draw_sample.sh", "phase 2: draw the exploratory open-source sample (network, gh auth)"),
    "09": ("step09_measure_histories.sh", "phase 2: measure the histories (long: one heavy job)"),
    "10": ("step10_model_histories.sh", "phase 2: the model on the histories; brief for lab note 2"),
    "11": ("step11_freeze.sh", "phase 3: power at the confirmatory design; the freeze checklist; brief for lab note 3"),
    "12": ("step12_confirm_paper_a.sh", "phase 4: paper A on ui-primary, its sessions read (LOCKED until plan-v1)"),
    "13": ("step13_confirm_paper_b.sh", "phase 5: paper B on the confirming samples (LOCKED until plan-v1)"),
}

NOTES = {
    "02": ("0", "labnotes/briefs/phase0.md", "the pipeline, its tests and parameter recovery"),
    "07": ("1", "labnotes/briefs/phase1.md", "petclinic through the pipeline: what holds, what changed"),
    "10": ("2", "labnotes/briefs/phase2.md", "people's histories, without handlers"),
    "11": ("3", "labnotes/briefs/phase3.md", "the freeze: decisions D1 to D11 and power"),
    "12": ("4", "labnotes/briefs/phase4.md", "paper A's verdicts"),
    "13": ("5", "labnotes/briefs/phase5.md", "paper B's verdicts"),
}


def names(what: str) -> list[str]:
    reg = registry.load()
    chains = [d for d in reg["datasets"] if d["kind"] == "chains" and d["role"] == "exploration"]
    if what == "petclinic":
        return [d["name"] for d in chains]
    if what == "petclinic-60":
        return [d["name"] for d in chains if d["stream"] == "petclinic"]
    if what == "petclinic-20":
        return [d["name"] for d in chains if d["stream"] == "petclinic-20"]
    if what == "histories-dry":
        return ["open-source-development"]
    if what == "histories":
        return ["open-source-explore"]
    if what == "paper-a":
        return [d["name"] for d in reg["datasets"] if d["role"] == "confirmation" and d["kind"] == "chains"]
    if what == "paper-b":
        return [d["name"] for d in reg["datasets"] if d["role"] == "confirmation" and d["kind"] == "history"]
    raise SystemExit(f"no such list: {what}")


def after(step: str) -> list[str]:
    step = step.zfill(2)
    reg = registry.load()
    tagged = registry.registered(reg["registration_tag"])
    nxt = {
        "01": ["./step02_selftest.sh"],
        "02": ["./step03_pin_chains.sh"],
        "03": ["./step04_measure_chains.sh            # all petclinic data sets; or name some: ./step04_measure_chains.sh NAME ..."],
        "04": ["./step05_relevance.sh                 # needs CLAUDE_CODE_OAUTH_TOKEN (claude setup-token); skip it and the model runs without relevance",
               "./step06_model.sh"],
        "05": ["./step06_model.sh"],
        "06": ["./step07_phase1_report.sh"],
        "07": ["./step08_draw_sample.sh               # needs the network and `gh auth login`"],
        "08": ["./step09_measure_histories.sh open-source-development   # the dry run on two repositories, first",
               "./step09_measure_histories.sh                          # then the exploratory sample"],
        "09": ["./step10_model_histories.sh"],
        "10": ["./step11_freeze.sh"],
        "11": ["The author: settle D1 to D11 in PLAN.md, commit, and set the tag plan-v1 yourself; then",
               "./step12_confirm_paper_a.sh           # refuses until plan-v1 is an ancestor of HEAD"],
        "12": ["./step13_confirm_paper_b.sh"],
        "13": [],
    }[step]
    if step in ("11",) and tagged:
        nxt = ["./step12_confirm_paper_a.sh"]
    return nxt


def main() -> None:
    a = sys.argv[1:]
    if a and a[0] == "names":
        print(" ".join(names(a[1])))
        return
    step = a[0].zfill(2)
    print()
    if step in NOTES:
        n, brief, about = NOTES[step]
        if (paths.ROOT / brief).exists():
            print(f"Lab note {n} can now be written ({about}).")
            print(f"  Brief:  {brief}   (every number with the file it came from, what ran, the open questions)")
            print(f"  Write the note in labnotes/YYYY-MM-DD-phase{n}-<title>.md and the blog draft in blog/.")
            print()
    cmds = after(step)
    if not cmds:
        print("Done: every step has run.")
        return
    print("Next:")
    for c in cmds:
        print(f"  {c}")


if __name__ == "__main__":
    main()
