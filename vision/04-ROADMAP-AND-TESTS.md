# 04 — Roadmap and Tests

## Vertical Slices

### Slice 1: C11 Memory Governor + `mmap` Ring + `int64` Meter
- **Deliverables:**
  - `include/cn2_nanocore.h`
  - `src/governor.c` (config validation, `RLIMIT_AS` enforcement, `int64` overflow-safe metering)
  - `src/ring.c` (64-byte cache-line aligned `mmap` ring buffer)
  - `tests/test_core.c` (unit tests for governor, ring wrap-around, overflow, and OOM ceiling rejection)
  - `Makefile` with `make verify` target
- **Acceptance Criteria:** Compiles cleanly under `-std=c11 -O2 -Wall -Wextra -Werror -pedantic` and passes all C unit tests.

### Slice 2: Scale-to-Zero Supervisor + Python FFI
- **Deliverables:**
  - `nanocore/ffi.py` (zero-dependency `ctypes` wrapper around `libnanocore.so`)
  - `nanocore/supervisor.py` (socket/on-demand wake, idle-timeout hibernation, zero-idle RAM release)
  - `tests/test_ffi.py` and `tests/test_supervisor.py` (`unittest` stdlib)
- **Acceptance Criteria:** `make verify` builds the shared library, runs C tests, and runs Python `unittest` suite offline.

### Slice 3: Adaptive Tiered LLM Router + CLI
- **Deliverables:**
  - `nanocore/router.py` (tiered model selection bounded by Layer 2 deterministic memory & `int64` budget)
  - `nanocore/cli.py` (CLI entrypoint for status, metering, and routed execution)
  - `tests/test_router.py`
- **Acceptance Criteria:** End-to-end `make verify` passes all C and Python tests, demonstrating that Layer 3 routing never exceeds Layer 2 ceilings.

## `make verify` Acceptance Criteria
1. Zero compiler warnings (`-Werror`).
2. Zero-float compliance in all metering paths.
3. 100% offline execution.
4. All C and Python `unittest` suites pass with exit code `0`.

## 4-Step Build Plan
1. **Step 0 — Repo Hygiene & Manifest:** Ignore `runtime/`, pin external engine specs in `runtime/manifest.lock`, and document the pluggable backend adapter layer.
2. **Step 1 — C11 Core (`core/`):** `cn2_nanocore.h`, `mem_governor.c`, `mmap_ring.c`, `usage_meter.c`, `supervisor.c`.
3. **Step 2 & 3 — Python SDK (`sdk/cn2_nanocore/`):** `ffi.py`, `supervisor.py`, `backends.py`, `router.py`, `cli.py`.
4. **Step 4 — Verification (`Makefile` & `tests/`):** `test_core.c`, `test_sdk_integration.py`, and `make verify`.
