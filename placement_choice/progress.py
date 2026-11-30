"""Progress lines for every long step, so a run never looks hung and its timings show how long a full
run will take (written to stderr, so a command's own output stays clean).

    p = Progress("measure petclinic", total=140, unit="chains")
    for ...:
        ...
        p.step(note="spring-chain3")       # a line at most every ``every`` seconds, and at the end
    p.done()

    with phase("measure spring-chain3", "instrument (Pull) over 60 units"):
        ...                                # a line on entry and one with the time taken on exit
"""

from __future__ import annotations

import sys
import time
from contextlib import contextmanager


def clock(seconds: float) -> str:
    s = int(round(seconds))
    if s < 60:
        return f"{s}s"
    if s < 3600:
        return f"{s // 60}m{s % 60:02d}s"
    return f"{s // 3600}h{s % 3600 // 60:02d}m"


def say(label: str, text: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {label}: {text}", file=sys.stderr, flush=True)


class Progress:
    def __init__(self, label: str, total: int | None = None, unit: str = "", every: float = 15.0):
        self.label, self.total, self.unit, self.every = label, total, unit, every
        self.n = 0
        self.start = self.last = time.monotonic()
        say(label, f"starting{f' {total} {unit}' if total is not None else ''}")

    def line(self, note: str = "") -> str:
        el = time.monotonic() - self.start
        if self.total:
            pct = 100 * self.n / self.total
            left = el / self.n * (self.total - self.n) if self.n else None
            text = f"{self.n}/{self.total} {self.unit} ({pct:.0f}%), {clock(el)} elapsed" + \
                   (f", about {clock(left)} left" if left is not None and self.n < self.total else "")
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
        say(self.label, f"done: {self.n} {self.unit} in {clock(time.monotonic() - self.start)}" + (f" · {note}" if note else ""))


@contextmanager
def phase(label: str, what: str):
    start = time.monotonic()
    say(label, f"{what} ...")
    try:
        yield
    finally:
        say(label, f"{what}: {clock(time.monotonic() - start)}")
