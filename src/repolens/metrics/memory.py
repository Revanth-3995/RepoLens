"""Cross-platform peak RSS and per-stage 50ms RSS sampling (Task F3)."""

from __future__ import annotations

import ctypes
import os
import sys
import threading
from collections.abc import Iterator
from contextlib import contextmanager


def get_peak_rss_bytes() -> int:
    """Return process peak resident set size in bytes."""
    if sys.platform == "win32":
        return _win32_rss_bytes(peak=True)
    return _posix_peak_rss_bytes()


def get_current_rss_bytes() -> int:
    """Return current process working set / RSS in bytes."""
    if sys.platform == "win32":
        return _win32_rss_bytes(peak=False)
    return _posix_peak_rss_bytes()


def _win32_rss_bytes(*, peak: bool) -> int:
    if sys.platform != "win32":
        return 0
    from ctypes import wintypes

    class ProcessMemoryCounters(ctypes.Structure):
        _fields_ = [
            ("cb", wintypes.DWORD),
            ("PageFaultCount", wintypes.DWORD),
            ("PeakWorkingSetSize", ctypes.c_size_t),
            ("WorkingSetSize", ctypes.c_size_t),
            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
            ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
            ("PagefileUsage", ctypes.c_size_t),
            ("PeakPagefileUsage", ctypes.c_size_t),
        ]

    try:
        kernel32 = ctypes.windll.kernel32
        psapi = ctypes.windll.psapi
        kernel32.GetCurrentProcess.restype = wintypes.HANDLE
        psapi.GetProcessMemoryInfo.argtypes = [
            wintypes.HANDLE,
            ctypes.POINTER(ProcessMemoryCounters),
            wintypes.DWORD,
        ]
        psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
        handle = kernel32.GetCurrentProcess()
        counters = ProcessMemoryCounters()
        counters.cb = ctypes.sizeof(ProcessMemoryCounters)
        if psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb):
            return int(counters.PeakWorkingSetSize if peak else counters.WorkingSetSize)
    except Exception:
        return 0
    return 0


def _posix_peak_rss_bytes() -> int:
    if sys.platform == "win32":
        return 0
    try:
        import resource

        usage = resource.getrusage(resource.RUSAGE_SELF)
        rss = int(usage.ru_maxrss)
        if sys.platform == "darwin":
            return rss
        return rss * 1024
    except Exception:
        return 0


def get_cpu_count() -> int:
    """Return logical CPU count safely."""
    return os.cpu_count() or 1


class StageMemorySampler:
    """Samples process RSS every 50ms in a background thread to attribute peak RSS per stage."""

    def __init__(self, interval_sec: float = 0.05) -> None:
        self._interval = interval_sec
        self._stage = "init"
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._peaks: dict[str, int] = {}
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        self._thread.join(timeout=1.0)

    @contextmanager
    def stage(self, name: str) -> Iterator[None]:
        with self._lock:
            self._stage = name
            cur = get_current_rss_bytes()
            self._peaks[name] = max(self._peaks.get(name, 0), cur)
        try:
            yield
        finally:
            with self._lock:
                cur = get_current_rss_bytes()
                self._peaks[name] = max(self._peaks.get(name, 0), cur)

    def stage_peaks(self) -> dict[str, int]:
        with self._lock:
            return dict(self._peaks)

    def _run(self) -> None:
        while not self._stop.wait(self._interval):
            cur = get_current_rss_bytes()
            with self._lock:
                st = self._stage
                self._peaks[st] = max(self._peaks.get(st, 0), cur)
