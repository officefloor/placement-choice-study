"""The brief for a lab note (PLAN.md §8.4): everything needed to write the note and its blog post,
gathered from generated outputs only.

    python -m placement_choice.brief PHASE [--dataset NAME ...]

Writes ``labnotes/briefs/phase<N>.md``: what ran (each output's manifest: step, date, commit, whether
the tree was clean, seeds), the generated tables to quote (each with its file), the settings of the
open decisions, the open decisions themselves (from PLAN.md §10), the note's four headings (labnotes/
README.md) with prompts, a plain outline for the blog post, and the next command. The brief is
regenerated each time; the note written from it is not edited afterwards.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
from pathlib import Path

from . import manifest, nextstep, paths, registry

TITLES = {
    "0": "Phase 0: building the pipeline",
    "1": "Phase 1: petclinic through the pipeline",
    "2": "Phase 2: people's code (open-source histories)",
    "3": "Phase 3: the freeze",
    "4": "Phase 4: paper A, the physics of placement",
    "5": "Phase 5: paper B, forces, not shape",
}
STEP_OF = {"0": "02", "1": "07", "2": "10", "3": "11", "4": "12", "5": "13"}

BLOG = {
    "0": ["What this study asks, in one picture: where new code lands, and why some classes swallow it all.",
          "Why build the measuring before looking: the confirmatory data are locked in the code.",
          "How we know the model is right: we invent data from known forces and check we get them back "
          "(parameter recovery), and R gets the same answers.",
          "What comes next: petclinic again, through the real pipeline."],
    "1": ["The picture: same amount of code per problem in both forms, very different places (S1).",
          "Births: how often each form opens a new class (H1).",
          "Size pulls, as a symptom (H2, a reading); sinew forces; the loop (H3, H7); black holes by volume (H4).",
          "What changed from the exploration and why (the comparison table), and what that means for the plan.",
          "Sinew read from change alone: gas clouds, single cores and several cores (the kinds of class)."],
    "2": ["People's code has no forms to compare: does sinew still force (H11)?",
          "Do the forces forecast where code goes and which classes become black holes, better than shape and "
          "code-quality metrics (S2, H12)?",
          "What this says about measuring erosion: forces first, shape after."],
    "3": ["What was decided and why (D1 to D11), and how much power the confirmatory design has.",
          "The registration: the plan is frozen, and only now are the locked data read."],
    "4": ["Paper A's verdicts as registered, for and against OfficeFloor alike."],
    "5": ["Paper B's verdicts: forces against shape, and what an erosion tool would measure."],
}


def manifests(root: Path) -> list[tuple[Path, dict]]:
    out = []
    for m in sorted(root.rglob(manifest.NAME)) if root.exists() else []:
        try:
            out.append((m.parent, json.loads(m.read_text())))
        except ValueError:
            continue
    return out


def open_decisions() -> list[str]:
    text = (paths.ROOT / "PLAN.md").read_text()
    sec = text.split("## 10. Open decisions", 1)[-1].split("\n## ", 1)[0]
    return [line for line in sec.splitlines() if re.match(r"\| \*\*D\d+", line)]


def embed(path: Path, demote: int = 2) -> list[str]:
    if not path.exists():
        return [f"_(not generated yet: `{path.relative_to(paths.ROOT)}`)_"]
    lines = path.read_text().splitlines()
    out = [f"Source: `{path.relative_to(paths.ROOT)}`", ""]
    for line in lines:
        out.append(("#" * demote + line) if line.startswith("#") else line)
    return out


def sources(phase: str, datasets: list[str]) -> list[tuple[str, Path]]:
    r = paths.RESULTS
    if phase == "0":
        return [("Tests", r / "selftest" / "TESTS.md"), ("Parameter recovery", r / "selftest" / "recovery" / "RECOVERY.md"),
                ("The tests where there is nothing to find", r / "selftest" / "size" / "SIZE.md"),
                ("R cross-check", r / "selftest" / "crosscheck" / "CROSSCHECK.md")]
    if phase == "1":
        return ([("Exploration beside pipeline", r / "phase1" / "COMPARISON.md")]
                + [(d, r / "model" / d / "REPORT.md") for d in datasets])
    if phase == "3":
        return [(f"Power from {d}", r / "power" / d / "POWER.md") for d in datasets]
    if phase in ("4", "5"):
        x = "A" if phase == "4" else "B"
        return ([(f"Paper {x}: the tests", r / f"paper{x}" / "table2_tests.md"),
                 (f"Paper {x}: every table and figure", r / f"paper{x}" / "INDEX.md")]
                + [(d, r / "model" / d / "REPORT.md") for d in datasets])
    return [(d, r / "model" / d / "REPORT.md") for d in datasets]


def write(phase: str, datasets: list[str]) -> Path:
    reg = registry.load()
    out = paths.BRIEFS / f"phase{phase}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    m = manifest.commit()
    L = [f"# Brief for lab note {phase}: {TITLES[phase][len(f'Phase {phase}: '):]}", "",
         f"Generated {dt.date.today().isoformat()} by `python -m placement_choice.brief {phase}` at commit "
         f"{m['commit'][:9]}{' (uncommitted changes!)' if m['dirty'] else ''}. Regenerated each time; quote only "
         "numbers below, and name the file each came from.", "",
         "## 1. What was run", "",
         "| Output | Step | Date | Commit | Clean | Seeds |", "|---|---|---|---|---|---|"]
    roots = {"0": [paths.RESULTS / "selftest"], "1": [paths.RESULTS / "measure", paths.RESULTS / "relevance",
                                                       paths.RESULTS / "model", paths.RESULTS / "phase1", paths.PINS],
             "3": [paths.RESULTS / "power"]}.get(phase, [paths.RESULTS / "measure", paths.RESULTS / "model"])
    seen = 0
    for root in roots:
        for d, doc in manifests(root):
            rel = str(d.relative_to(paths.ROOT))
            if phase not in ("0", "3") and datasets and root.name in ("measure", "model") and \
                    not any(f"/{x}" in "/" + rel for x in datasets):
                continue
            seen += 1
            if seen > 60:
                continue
            L.append(f"| `{rel}` | {doc.get('step')} | {doc.get('date', '')[:16]} | {doc['study']['commit'][:9]} | "
                     f"{'no' if doc['study']['dirty'] else 'yes'} | {json.dumps(doc.get('seeds') or {})} |")
    if seen > 60:
        L.append(f"| … and {seen - 60} more manifests under the same directories | | | | | |")
    L += ["", "## 2. What was found (generated tables to quote)", ""]
    for title, path in sources(phase, datasets):
        L += [f"### {title}", ""] + embed(path, 3) + [""]
    L += ["## 3. Settings of the open decisions in these runs", "", "```yaml"]
    L += [f"{k}: {v}" for k, v in registry.model(reg).items()] + ["```", "",
          "## 4. Open decisions (PLAN.md §10): what this phase says about each", ""]
    L += ["| Decision | Notes |", "|---|---|"] + open_decisions() + [""]
    L += ["## 5. The note's headings (labnotes/README.md), with prompts", "",
          "1. **What was run:** the steps above and their manifests (commit, inputs, seeds). Any run on a dirty tree "
          "must be rerun before it is quoted.",
          "2. **What was found:** only numbers from section 2, each with its file.",
          "3. **What changed as a result:** code, measures or plan, each with its PLAN.md §11 row.",
          "4. **What it means for the plan:** for each open decision in section 4, and for the next phase.", "",
          "## 6. Blog post outline (the author's blog, in the author's voice; drafts in blog/)", ""]
    L += [f"{i}. {x}" for i, x in enumerate(BLOG.get(phase, []), 1)]
    L += ["", "Plain picture first, the term second; OfficeFloor's results reported as prominently against it as for it.", "",
          "## 7. Next", ""] + [f"    {c}" for c in nextstep.after(STEP_OF[phase])] + [""]
    out.write_text("\n".join(L) + "\n")
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("phase", choices=list(TITLES))
    ap.add_argument("--dataset", nargs="*", default=[])
    a = ap.parse_args()
    print(write(a.phase, a.dataset))


if __name__ == "__main__":
    main()
