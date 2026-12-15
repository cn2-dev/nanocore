# 03 — Agent Rules & Engineering Standards

## 1. C11 Coding Standards
- Compile all C sources with:
  `-std=c11 -O2 -Wall -Wextra -Werror -pedantic`
- Zero compiler warnings permitted.
- Every `malloc`, `calloc`, `mmap`, and file descriptor acquisition must have a paired cleanup path on both normal exit and error unwind.
- No global mutable state; all state is encapsulated in opaque handles (`cn2_governor_t *`, `cn2_ring_t *`).

## 2. Zero-Float Enforcement
- **Forbidden in metering/accounting:** `float`, `double`, `long double`, and Python `float` are strictly banned in memory, CPU, token, and microcredit calculations.
- **Required types:** `int64_t` in C11, `int` in Python.
- Use integer division and micro-units (e.g., `cpu_us`, `microcredits`) instead of fractional units.

## 3. Fail-Closed Validation
- Validate all pointer arguments (`NULL` checks), buffer sizes, and numeric bounds at every public API boundary.
- Reject negative capacities, negative usage deltas, or `int64_t` overflows before mutating any state.
- Python `ctypes` bindings must verify C return codes (`cn2_status_t != CN2_OK`) and raise explicit exceptions rather than silently continuing.

## 4. Offline Deterministic Testing
- `make verify` must run 100% offline with zero network calls, zero external API keys, and zero non-deterministic flakiness.
- All unit and integration tests must be reproducible across runs.

## 5. 6-Gate OpSec
1. No hardcoded secrets, tokens, or credentials.
2. No private financial, trading, or proprietary strategy paths.
3. Strict input validation on all IPC/CLI/FFI boundaries.
4. No unauthenticated network listeners.
5. Offline-only test suite.
6. Explicit resource zeroing/cleanup on teardown.
