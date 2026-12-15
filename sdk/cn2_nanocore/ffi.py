"""Zero-dependency ctypes bridge to libnanocore."""

import ctypes
import os
from dataclasses import dataclass
from pathlib import Path


class NanocoreError(RuntimeError):
    """Raised when the C11 deterministic core returns a non-OK status."""

    def __init__(self, code: int, message: str = "") -> None:
        self.code = int(code)
        super().__init__(f"nanocore error {self.code}: {message}".strip())


class _CConfig(ctypes.Structure):
    _fields_ = [
        ("max_rss_bytes", ctypes.c_int64),
        ("max_as_bytes", ctypes.c_int64),
        ("budget_microcredits", ctypes.c_int64),
        ("idle_timeout_ms", ctypes.c_int64),
    ]


class _CMeter(ctypes.Structure):
    _fields_ = [
        ("cpu_us", ctypes.c_int64),
        ("peak_rss_bytes", ctypes.c_int64),
        ("tokens_in", ctypes.c_int64),
        ("tokens_out", ctypes.c_int64),
        ("microcredits_spent", ctypes.c_int64),
    ]


@dataclass(frozen=True)
class Config:
    max_rss_bytes: int
    max_as_bytes: int
    budget_microcredits: int
    idle_timeout_ms: int


@dataclass(frozen=True)
class Meter:
    cpu_us: int
    peak_rss_bytes: int
    tokens_in: int
    tokens_out: int
    microcredits_spent: int


def _default_lib_path() -> str:
    env_path = os.environ.get("NANOCORE_LIB_PATH")
    if env_path:
        return env_path
    root = Path(__file__).resolve().parents[2]
    for name in ("libnanocore.so", "libnanocore.dll", "libnanocore.dylib"):
        candidate = root / "build" / name
        if candidate.exists():
            return str(candidate)
    return str(root / "build" / "libnanocore.so")


class NanocoreFFI:
    """Thin ctypes wrapper around the C11 deterministic core."""

    def __init__(self, lib_path: str | None = None) -> None:
        path = lib_path or _default_lib_path()
        self.lib = ctypes.CDLL(path)
        self._bind()

    def _bind(self) -> None:
        L = self.lib
        L.cn2_governor_create.argtypes = [ctypes.POINTER(_CConfig), ctypes.POINTER(ctypes.c_void_p)]
        L.cn2_governor_create.restype = ctypes.c_int

        L.cn2_governor_destroy.argtypes = [ctypes.c_void_p]
        L.cn2_governor_destroy.restype = None

        L.cn2_governor_check_alloc.argtypes = [ctypes.c_void_p, ctypes.c_int64]
        L.cn2_governor_check_alloc.restype = ctypes.c_int

        L.cn2_governor_record_usage.argtypes = [
            ctypes.c_void_p,
            ctypes.c_int64,
            ctypes.c_int64,
            ctypes.c_int64,
            ctypes.c_int64,
            ctypes.c_int64,
        ]
        L.cn2_governor_record_usage.restype = ctypes.c_int

        L.cn2_governor_get_meter.argtypes = [ctypes.c_void_p, ctypes.POINTER(_CMeter)]
        L.cn2_governor_get_meter.restype = ctypes.c_int

        L.cn2_governor_remaining_budget.argtypes = [ctypes.c_void_p]
        L.cn2_governor_remaining_budget.restype = ctypes.c_int64

        L.cn2_ring_create.argtypes = [ctypes.c_char_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_void_p)]
        L.cn2_ring_create.restype = ctypes.c_int

        L.cn2_ring_destroy.argtypes = [ctypes.c_void_p]
        L.cn2_ring_destroy.restype = None

        L.cn2_ring_push.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t]
        L.cn2_ring_push.restype = ctypes.c_int

        L.cn2_ring_pop.argtypes = [
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_size_t,
            ctypes.POINTER(ctypes.c_size_t),
        ]
        L.cn2_ring_pop.restype = ctypes.c_int

        L.cn2_supervisor_create.argtypes = [ctypes.c_int64, ctypes.POINTER(ctypes.c_void_p)]
        L.cn2_supervisor_create.restype = ctypes.c_int

        L.cn2_supervisor_destroy.argtypes = [ctypes.c_void_p]
        L.cn2_supervisor_destroy.restype = None

        L.cn2_supervisor_wake.argtypes = [ctypes.c_void_p, ctypes.c_int64]
        L.cn2_supervisor_wake.restype = ctypes.c_int

        L.cn2_supervisor_touch.argtypes = [ctypes.c_void_p, ctypes.c_int64]
        L.cn2_supervisor_touch.restype = ctypes.c_int

        L.cn2_supervisor_reap_idle.argtypes = [
            ctypes.c_void_p,
            ctypes.c_int64,
            ctypes.POINTER(ctypes.c_int32),
        ]
        L.cn2_supervisor_reap_idle.restype = ctypes.c_int

        L.cn2_supervisor_state.argtypes = [ctypes.c_void_p]
        L.cn2_supervisor_state.restype = ctypes.c_int

    @staticmethod
    def _check(rc: int, msg: str = "") -> None:
        if rc != 0:
            raise NanocoreError(rc, msg)

    def create_governor(self, cfg: Config) -> ctypes.c_void_p:
        c_cfg = _CConfig(
            max_rss_bytes=int(cfg.max_rss_bytes),
            max_as_bytes=int(cfg.max_as_bytes),
            budget_microcredits=int(cfg.budget_microcredits),
            idle_timeout_ms=int(cfg.idle_timeout_ms),
        )
        handle = ctypes.c_void_p()
        self._check(self.lib.cn2_governor_create(ctypes.byref(c_cfg), ctypes.byref(handle)), "governor_create")
        return handle

    def destroy_governor(self, handle: ctypes.c_void_p) -> None:
        if handle:
            self.lib.cn2_governor_destroy(handle)

    def record_usage(
        self,
        handle: ctypes.c_void_p,
        cpu_us: int,
        rss_bytes: int,
        tokens_in: int,
        tokens_out: int,
        microcredits: int,
    ) -> None:
        rc = self.lib.cn2_governor_record_usage(
            handle,
            int(cpu_us),
            int(rss_bytes),
            int(tokens_in),
            int(tokens_out),
            int(microcredits),
        )
        self._check(rc, "record_usage")

    def get_meter(self, handle: ctypes.c_void_p) -> Meter:
        m = _CMeter()
        self._check(self.lib.cn2_governor_get_meter(handle, ctypes.byref(m)), "get_meter")
        return Meter(
            cpu_us=int(m.cpu_us),
            peak_rss_bytes=int(m.peak_rss_bytes),
            tokens_in=int(m.tokens_in),
            tokens_out=int(m.tokens_out),
            microcredits_spent=int(m.microcredits_spent),
        )

    def remaining_budget(self, handle: ctypes.c_void_p) -> int:
        return int(self.lib.cn2_governor_remaining_budget(handle))
