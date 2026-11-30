"""Open-source histories: drawing a sample and measuring its repositories (PLAN.md §5, phase 2).

    python -m placement_choice.histories draw SAMPLE

A sample is drawn with the pinned open-source-repository-sampler (lib/sampler), or copied where
runs.yaml says (``copy_from``: a sample already drawn; ``csv``: another study's, at its pinned
commit). The lock applies to every route: a confirmation sample is not drawn, copied or read before
the registration.

Measuring: the sampler's ``run`` clones each usable repository whole at its pinned commit, calls
``measure repo`` on it, and deletes the clone. ``workers`` repositories are read at once, each
worker's Java held to its share of the memory (the machine has 14 GB: keep this small). A repository
that fails is read again alone; what still fails is listed in failed.txt.

A confirmation sample drops any repository also in a sample named in its ``drop_overlap_with`` when it
is read: so the exploration draw never needs to list the locked samples to avoid them.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import shutil
import subprocess
import time
import sys
from pathlib import Path

from .progress import Progress, phase
from . import gitio, manifest, paths, registry

SAMPLER = paths.LIB / "sampler" / "bin" / "open-source-repository-sampler"
CSV_NAME = "open-source-repository-sample.csv"
MEMORY_SHARE = 0.6


def sample_csv(name: str) -> Path:
    return paths.SAMPLES / name / CSV_NAME


def draw(reg: dict, name: str) -> Path:
    spec = registry.sample(reg, name)
    out = paths.SAMPLES / name
    if sample_csv(name).exists():
        print(f"{name}: already drawn ({sample_csv(name)}); a sample is drawn once")
        return sample_csv(name)
    out.mkdir(parents=True, exist_ok=True)
    if spec.get("copy_from"):
        src = Path(spec["copy_from"]).expanduser()
        for f in src.iterdir():
            shutil.copy2(f, out / f.name)
    elif spec.get("csv"):
        c = spec["csv"]
        repo = Path(c["repo"]).expanduser()
        gitio.ensure_at(repo, c["remote"], c["ref"])
        sample_csv(name).write_text(gitio.show(repo, c["ref"], c["path"]))
    else:
        cmd = [str(SAMPLER), "sample", "--langs", "java", "--tiers", ",".join(spec.get("tiers", ["high", "mid", "low"])),
               "--target", str(spec["target"]), "--seed", str(spec["seed"]), "--out-dir", str(out)]
        for key in ("as_of", "min_functions", "min_files_with_functions", "min_commits", "min_agent_commits", "max_clones"):
            if spec.get(key) is not None:
                cmd += [f"--{key.replace('_', '-')}", str(spec[key])]
        if spec.get("exclude_owners"):
            cmd += ["--exclude-owners", ",".join(spec["exclude_owners"])]
        with phase(f"draw {name}", f"the sampler choosing {spec['target']} repositories (its own lines follow)",
                   items=int(spec["target"]), kind="sampler draw"):
            subprocess.run(cmd, check=True)
    manifest.write(out, f"draw sample {name}", seeds={"sample": spec.get("seed")}, settings=spec)
    return sample_csv(name)


def _rows(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open() as f:
        return list(csv.DictReader(f))


def chosen(reg: dict, name: str) -> list[dict]:
    """The usable Java repositories of a sample that are read: with ``per_tier``, the first that many of
    each tier in the order of the draw; without those in the samples it drops overlap with."""
    spec = registry.sample(reg, name)
    rows = [r for r in _rows(sample_csv(name)) if r.get("status") == "usable" and r.get("language") == "java"]
    drop = set()
    for other in spec.get("drop_overlap_with", []):
        drop |= {r["full_name"] for r in _rows(sample_csv(other))}
    rows = [r for r in rows if r["full_name"] not in drop]
    if spec.get("per_tier"):
        rows.sort(key=lambda r: int(r.get("draw") or 0))
        seen: dict[str, int] = {}
        kept = []
        for r in rows:
            seen[r.get("tier", "")] = seen.get(r.get("tier", ""), 0) + 1
            if seen[r.get("tier", "")] <= spec["per_tier"]:
                kept.append(r)
        rows = kept
    return rows


def repo_dir(dataset: str, full_name: str) -> Path:
    return paths.RESULTS / "measure" / dataset / full_name.replace("/", "__")


def heap_mb(workers: int) -> int:
    try:
        total = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") // (1024 * 1024)
    except (ValueError, OSError):
        total = 8192
    return max(768, int(total * MEMORY_SHARE / max(workers, 1)))


def _run(dataset: str, rows_csv: Path, tag: str, heap: int | None) -> subprocess.Popen:
    logs = paths.RESULTS / "measure" / dataset / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    cmd = [str(SAMPLER), "run", str(rows_csv), "--deep", "--langs", "java",
           "--work-dir", str(paths.WORK / "clones" / tag), "--run-log", str(logs / f"{tag}.jsonl"), "--",
           sys.executable, "-m", "placement_choice.measure", "repo", "--path", "{path}", "--name", "{full_name}",
           "--dataset", dataset]
    env = dict(os.environ)
    if heap:
        env["JAVA_TOOL_OPTIONS"] = (env.get("JAVA_TOOL_OPTIONS", "") + f" -Xmx{heap}m").strip()
    return subprocess.Popen(cmd, cwd=paths.ROOT, env=env, stdout=(logs / f"{tag}.out").open("w"),
                            stderr=subprocess.STDOUT)


def _write(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def _wait(procs: list, dataset: str, total: int, todo, note: str, every: float = 30.0) -> None:
    """Wait for the sampler's workers, with a progress line every ``every`` seconds: repositories with a
    manifest (measured, or found empty) out of the sample."""
    prog = Progress(f"measure {dataset}", total=total, unit="repositories", every=0)
    prog.n = total - len(todo())
    start = prog.n
    while any(p.poll() is None for p in procs):
        time.sleep(every)
        done = total - len(todo())
        prog.n = done
        prog.step(0, note=f"{note}; {done - start} this run; logs in results/measure/{dataset}/logs")
    prog.n = total - len(todo())
    prog.done(note)


def measure_dataset(reg: dict, dataset: str, force: bool = False, workers: int = 2) -> dict:
    ds = registry.dataset(reg, dataset)
    rows = chosen(reg, ds["sample"])
    if not rows:
        raise SystemExit(f"{dataset}: sample {ds['sample']} has no usable repositories (drawn? step08)")
    if force:
        for r in rows:
            shutil.rmtree(repo_dir(dataset, r["full_name"]), ignore_errors=True)
    todo = lambda: [r for r in rows if manifest.read(repo_dir(dataset, r["full_name"])) is None]
    left = todo()
    counts = {"repositories": len(rows), "to_read": len(left), "workers": 0, "retried_alone": 0, "failed": 0}
    logs = paths.RESULTS / "measure" / dataset / "logs"
    for old in logs.glob("*.jsonl") if logs.exists() else []:
        old.unlink()
    if left:
        ordered = sorted(left, key=lambda r: (-int(r.get("nloc") or 0), r["full_name"]))
        parts = [p for p in (ordered[i::workers] for i in range(max(1, min(workers, len(left))))) if p]
        counts["workers"] = len(parts)
        procs = []
        for k, part in enumerate(parts):
            _write(logs / f"part{k:02d}.csv", part)
            procs.append(_run(dataset, logs / f"part{k:02d}.csv", f"part{k:02d}", heap_mb(len(parts)) if len(parts) > 1 else None))
        _wait(procs, dataset, len(rows), todo, f"{len(parts)} workers")
        left = todo()
        if left and len(parts) > 1:
            counts["retried_alone"] = len(left)
            _write(logs / "alone.csv", left)
            _wait([_run(dataset, logs / "alone.csv", "alone", None)], dataset, len(rows), todo,
                  f"retrying {len(left)} alone")
            left = todo()
    counts["failed"] = len(left)
    out = paths.RESULTS / "measure" / dataset
    (out / "failed.txt").write_text("".join(r["full_name"] + "\n" for r in left))
    (out / "run.json").write_text(json.dumps(counts, indent=1) + "\n")
    print(f"{dataset}: {counts}")
    return counts


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("draw")
    d.add_argument("sample")
    a = ap.parse_args()
    reg = registry.load()
    print(draw(reg, a.sample))


if __name__ == "__main__":
    main()
