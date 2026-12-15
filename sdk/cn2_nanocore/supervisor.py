"""Scale-to-zero lifecycle supervisor backed by C11 state machine."""

import ctypes
from .ffi import NanocoreFFI


class ScaleToZeroSupervisor:
    """Manages on-demand wake and idle hibernation with zero-idle RAM release."""

    STATE_HIBERNATING = 0
    STATE_ACTIVE = 1

    def __init__(self, ffi: NanocoreFFI, idle_timeout_ms: int) -> None:
        self._ffi = ffi
        self._handle = ctypes.c_void_p()
        rc = ffi.lib.cn2_supervisor_create(int(idle_timeout_ms), ctypes.byref(self._handle))
        ffi._check(rc, "supervisor_create")

    def close(self) -> None:
        if self._handle:
            self._ffi.lib.cn2_supervisor_destroy(self._handle)
            self._handle = ctypes.c_void_p()

    def wake(self, now_ms: int) -> None:
        rc = self._ffi.lib.cn2_supervisor_wake(self._handle, int(now_ms))
        self._ffi._check(rc, "supervisor_wake")

    def touch(self, now_ms: int) -> None:
        rc = self._ffi.lib.cn2_supervisor_touch(self._handle, int(now_ms))
        self._ffi._check(rc, "supervisor_touch")

    def reap_idle(self, now_ms: int) -> bool:
        did_hib = ctypes.c_int32(0)
        rc = self._ffi.lib.cn2_supervisor_reap_idle(self._handle, int(now_ms), ctypes.byref(did_hib))
        self._ffi._check(rc, "supervisor_reap_idle")
        return bool(did_hib.value)

    @property
    def state(self) -> int:
        return int(self._ffi.lib.cn2_supervisor_state(self._handle))
