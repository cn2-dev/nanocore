"""Embeddable NanoCore client wrapper."""

from dataclasses import dataclass
import ctypes
from pathlib import Path

from .ffi import NanocoreFFI, Config, Meter
from .supervisor import ScaleToZeroSupervisor


class NanoCoreClient:
    """Thin wrapper providing a 3‑method embeddable API."""

    def __init__(self,
                 max_rss_bytes: int = 6 * 1024 * 1024,
                 max_as_bytes: int = 128 * 1024 * 1024,
                 budget_microcredits: int = 1000,
                 idle_timeout_ms: int = 5000):
        self._ffi = NanocoreFFI()
        cfg = Config(max_rss_bytes, max_as_bytes, budget_microcredits, idle_timeout_ms)
        self._gov_handle = self._ffi.create_governor(cfg)
        self._sup = ScaleToZeroSupervisor(self._ffi, idle_timeout_ms)

    def infer(self, payload: dict) -> dict:
        """
        Run a bounded inference workload.
        This method records usage and returns a dummy result;
        a real app would invoke the backend command here.
        """
        self._ffi.record_usage(
            self._gov_handle,
            cpu_us=1000,
            rss_bytes=1024 * 1024,
            tokens_in=10,
            tokens_out=5,
            microcredits=100,
        )
        return {"result": "simulated"}

    def run_daemon(self, func, *args, **kwargs):
        """
        Execute ``func`` in a scale‑to‑zero worker.
        ``func`` should be a callable that accepts the supplied arguments.
        """
        # Wake the supervisor (creates a worker)
        now = 1000  # ms
        self._sup.wake(now)
        # Run the user function in the worker context
        result = func(*args, **kwargs)
        # Keep the worker active briefly
        self._sup.touch(now + 500)
        # Reap idle after the timeout
        self._sup.reap_idle(now + 1000, did_hibernate=False)
        return result

    def usage_report(self) -> Meter:
        """Return the current usage meter."""
        return self._ffi.get_meter(self._gov_handle)