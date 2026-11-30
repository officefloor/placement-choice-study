"""Progress lines for every long step, so a run never looks hung and its timings show how long a full
run will take (written to stderr, so a command's own output stays clean).

Counted work says how far it is and how long is left:

    p = Progress("measure petclinic", total=140, unit="chains")
    for ...:
        ...
        p.step(note="spring-chain3")       # a line at most every ``every`` seconds, and at the end
    p.done()

A stretch with no count of its own (one batch call to Java, R or the sampler) says so when it starts,
with when it is expected to finish, and keeps saying it is still running, every minute, until it
ends:

    with phase("measure spring-chain3", "the instrument", items=60, kind="instrument"):
        ...

The estimate is the seconds per item of the same ``kind`` in earlier runs on this machine (kept in
``.tmp/timings.json``, the last 20 of each kind), or, before any, a rough first guess (said so).

    python -m placement_choice.progress run --kind tests --label tests -- CMD ...

runs a command as such a stretch (the step scripts use it for the tests).
"""

from __future__ import annotations

import json
import subprocess
import sys
import threading
import time
from contextlib import contextmanager
from pathlib import Path

TIMINGS = Path(__file__).resolve().parent.parent / ".tmp" / "timings.json"
HEARTBEAT = 60.0

#: First guesses, in seconds per item (or in all, where a stretch has no items), until this machine
#: has timed the kind itself.
GUESS = {
    "instrument": 2.0,            # per change: Pull and RefactoringMiner
    "trees": 1.0,                 # per unit: the classes and shape of the tree before it
    "ck and pmd": 1.5,            # per tree read
    "sinew": 0.002,               # per placement
    "sampler draw": 4.0,          # per repository wanted
    "R cross-check": 30.0,
    "tests": 180.0,
    "point estimates": 0.004,     # per class choice
}


def clock(seconds: float) -> str:
    s = int(round(max(seconds, 0)))
    if s < 60:
        return f"{s}s"
    if s < 3600:
        return f"{s // 60}m{s % 60:02d}s"
    return f"{s // 3600}h{s % 3600 // 60:02d}m"


def at(seconds_from_now: float) -> str:
    return time.strftime("%H:%M", time.localtime(time.time() + seconds_from_now))


def say(label: str, text: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {label}: {text}", file=sys.stderr, flush=True)


class Progress:
    def __init__(self, label: str, total: int | None = None, unit: str = "", every: float = 15.0):
        self.label, self.total, self.unit, self.every = label, total, unit, every
        self.n = 0
        self.start = self.last = time.monotonic()
        say(label, f"starting{f' {total} {unit}' if total is not None else ''}")
        # a line a minute when nothing else was said (one item can take long: a bootstrap draw of 300
        # repositories, a chain's Java pass); stopped by done()
        self._stop = threading.Event()
        threading.Thread(target=self._beat, daemon=True).start()

    def _beat(self) -> None:
        while not self._stop.wait(HEARTBEAT):
            if time.monotonic() - self.last >= HEARTBEAT:
                self.last = time.monotonic()
                say(self.label, "still working: " + self.line())

    def line(self, note: str = "") -> str:
        el = time.monotonic() - self.start
        if self.total:
            pct = 100 * self.n / self.total
            left = el / self.n * (self.total - self.n) if self.n else None
            text = f"{self.n}/{self.total} {self.unit} ({pct:.0f}%), {clock(el)} elapsed" + \
                   (f", about {clock(left)} left (~{at(left)})" if left is not None and self.n < self.total else "")
        else:
            text = f"{self.n} {self.unit}, {clock(el)} elapsed"
        return text + (f" · {note}" if note else "")

    def step(self, k: int = 1, note: str = "") -> None:
        self.n += k
        now = time.monotonic()
        if now - self.last >= self.every or (self.total and self.n >= self.total):
            self.last = now
            say(self.label, self.line(note))

    def done(self, note: str = "") -> None:
        self._stop.set()
        say(self.label, f"done: {self.n} {self.unit} in {clock(time.monotonic() - self.start)}" + (f" · {note}" if note else ""))


# ---- timed stretches ----

def _load() -> dict:
    try:
        return json.loads(TIMINGS.read_text())
    except (OSError, ValueError):
        return {}


def _record(kind: str, seconds: float, items: int | None) -> None:
    try:
        t = _load()
        t.setdefault(kind, []).append(seconds / items if items else seconds)
        t[kind] = t[kind][-20:]
        TIMINGS.parent.mkdir(parents=True, exist_ok=True)
        TIMINGS.write_text(json.dumps(t, indent=1) + "\n")
    except OSError:
        pass


def estimate(kind: str | None, items: int | None) -> tuple[float | None, str]:
    """Seconds expected, and where the figure comes from."""
    if not kind:
        return None, "no estimate: not timed before"
    past = _load().get(kind)
    if past:
        rate = sorted(past)[len(past) // 2]
        return rate * (items or 1), f"from {len(past)} earlier run{'s' if len(past) > 1 else ''} on this machine"
    if kind in GUESS:
        return GUESS[kind] * (items or 1), "a rough first guess"
    return None, "no estimate yet: this first run is timed for the next"


@contextmanager
def phase(label: str, what: str, items: int | None = None, kind: str | None = None):
    """A stretch with no progress of its own: its start, its expected end, a line a minute while it
    runs, and its time at the end (recorded for the next estimate)."""
    start = time.monotonic()
    expect, source = estimate(kind, items)
    if expect is not None and expect >= 20:
        say(label, f"{what}: no progress lines during this stretch; started {time.strftime('%H:%M:%S')}, "
                   f"expected about {clock(expect)} (finish ~{at(expect)}; {source}) ...")
    elif expect is None:
        say(label, f"{what}: started {time.strftime('%H:%M:%S')} ({source}; a line a minute while it runs) ...")
    else:
        say(label, f"{what} ... (expected about {clock(expect)})")
    stop = threading.Event()

    def beat():
        while not stop.wait(HEARTBEAT):
            el = time.monotonic() - start
            if expect is None:
                say(label, f"{what}: still running, {clock(el)} elapsed")
            elif el <= expect:
                say(label, f"{what}: still running, {clock(el)} elapsed, about {clock(expect - el)} left (~{at(expect - el)})")
            else:
                say(label, f"{what}: still running, {clock(el)} elapsed, {clock(el - expect)} past the estimate")

    t = threading.Thread(target=beat, daemon=True)
    t.start()
    ok = False
    try:
        yield
        ok = True
    finally:
        stop.set()
        el = time.monotonic() - start
        if ok and kind:
            _record(kind, el, items)
        say(label, f"{what}: {clock(el)}" + ("" if ok else " (stopped)"))


def main() -> None:
    import argparse
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="run a command as a timed stretch, with a line a minute while it runs")
    r.add_argument("--kind", required=True)
    r.add_argument("--label", required=True)
    r.add_argument("command", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    cmd = a.command[1:] if a.command[:1] == ["--"] else a.command
    rc = 1
    try:
        with phase(a.label, a.kind, kind=a.kind):
            rc = subprocess.run(cmd).returncode
            if rc:
                raise SystemExit(rc)
    except SystemExit as e:
        sys.exit(e.code)
    sys.exit(rc)


if __name__ == "__main__":
    main()
