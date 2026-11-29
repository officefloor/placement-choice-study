"""Pin the chains of each data set (step03): their heads, recorded in pins/heads.tsv.

    python -m placement_choice.pin --dataset NAME [NAME ...]

Exploration chains are pinned at the heads placement-gravity-study recorded, so phase 1 measures what
the exploration read. Confirmation chains are pinned from their remotes after the lock opens: every
chain the data set names, each complete, or none. A head once pinned is never replaced.
"""

from __future__ import annotations

import argparse

from . import chains, manifest, paths, registry


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", nargs="+", required=True)
    a = ap.parse_args()
    reg = registry.load()
    for name in a.dataset:
        ds = registry.dataset(reg, name)
        if ds["kind"] != "chains":
            raise SystemExit(f"{name}: a history is drawn (step08), not pinned")
        rows = chains.pin_from_predecessor(reg, ds) if ds["role"] == "exploration" else chains.pin_from_remote(reg, ds)
        chains.write_heads(rows)
        arms: dict[str, list[int]] = {}
        for r in rows:
            arms.setdefault(r["arm"], []).append(r["chain"])
        print(f"{name}: " + "; ".join(f"{k} chains {sorted(v)}" for k, v in sorted(arms.items())))
    manifest.write(paths.PINS, "pin chains", inputs={"predecessor heads": chains.PREDECESSOR_HEADS})


if __name__ == "__main__":
    main()
