"""High-resolution per-stage wall-clock timing."""

from __future__ import annotations

import time
from collections.abc import Iterator
from contextlib import contextmanager


class StageTimer:
    """Records wall-clock durations in milliseconds per named stage."""

    def __init__(self) -> None:
        self._start_ns = time.perf_counter_ns()
        self._stages_ms: dict[str, float] = {}

    @contextmanager
    def stage(self, name: str) -> Iterator[None]:
        """Time a named pipeline stage."""
        t0 = time.perf_counter_ns()
        try:
            yield
        finally:
            t1 = time.perf_counter_ns()
            self._stages_ms[name] = round((t1 - t0) / 1_000_000.0, 3)

    def timings_ms(self) -> dict[str, float]:
        """Return per-stage timings plus total elapsed wall time in ms."""
        total = round((time.perf_counter_ns() - self._start_ns) / 1_000_000.0, 3)
        out = dict(self._stages_ms)
        out["total"] = total
        return out
