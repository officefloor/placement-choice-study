"""Where things are. Every output is under results/; every step writes a manifest beside its outputs."""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(os.environ.get("PCS_ROOT", Path(__file__).resolve().parent.parent))
REGISTRY = ROOT / "runs.yaml"
RESULTS = ROOT / "results"
PINS = ROOT / "pins"
HEADS = PINS / "heads.tsv"
SAMPLES = ROOT / "samples"
WORK = ROOT / ".tmp"
LIB = ROOT / "lib"
BRIEFS = ROOT / "labnotes" / "briefs"
INSTRUMENT_CP = f"{LIB / 'officefloorslim.jar'}:{ROOT / 'instrument' / 'classes'}"
REFACTOR_CP = f"{ROOT / 'refactor' / 'target' / 'classes'}:{ROOT / 'refactor' / 'target' / 'lib'}/*"
