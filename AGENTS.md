# AGENTS.md — `cn2-dev/nanocore`

> **Single Source of Truth:** All architectural decisions, C11 ABI contracts, memory bounds, and roadmap slices live in the repo. Read the documentation before writing any code.

## Mandatory Governance

### 1. Law 24 — 4-Layer Deterministic Boundary
All `nanocore` components strictly obey the 4-layer hierarchy:

1. **Compute & Data (Speed):** Raw `mmap` NVMe/SSD layer streaming, 64-byte cache-line aligned ring buffers, and quantized GGUF weight access (`llama.cpp` wrapper).
2. **Deterministic Core (Hard Memory Caps, Scale-to-Zero Lifecycle & `int64` Metering):** C11 memory governor (`RLIMIT_AS` / `RLIMIT_DATA` ceilings), socket/on-demand hibernation, and exact `int64_t` resource accounting.
3. **AI & Agent Layer (Adaptive Routing):** Tiered LLM routing (tiny/medium/large model selection based on prompt complexity and remaining deterministic budget).
4. **Full-Stack Interface (CLI/SDK):** Zero-dependency Python stdlib (`ctypes`) FFI bindings and CLI.

**Invariant:** The AI & Agent Layer (Layer 3) **never** overrides deterministic memory ceilings, `RLIMIT_AS` caps, or `int64` budget limits enforced by Layer 2.

### 2. Zero-Float Rule
- **No floating-point arithmetic (`float`, `double`, `long double`, Python `float`)** is permitted in any memory, CPU, token, or microcredit metering path.
- All accounting uses signed 64-bit integers (`int64_t` in C11, `int` in Python) with explicit overflow checks and fail-closed saturation/rejection.

### 3. Build & Language Discipline
- **Core Runtime:** Strict C11 compiled with `-std=c11 -O2 -Wall -Wextra -Werror -pedantic`.
- **FFI & CLI:** Zero-dependency Python 3 standard library (`ctypes`, `socket`, `os`, `sys`, `json`, `unittest`) only. No third-party runtime dependencies in the core.

### 4. 6-Gate OpSec
1. Zero hardcoded secrets, API keys, tokens, or passwords.
2. Zero private financial, trading, or proprietary strategy paths.
3. Fail-closed validation on all external inputs, IPC messages, and config bounds.
4. No unauthenticated network listeners or arbitrary code execution surfaces.
5. Deterministic, offline-capable test suite (`make verify`) with zero network calls.
6. Explicit resource cleanup (`munmap`, `close`, `free`) on every exit and error path.

## Detailed Specifications
- [01-VISION-AND-GOALS.md](vision/01-VISION-AND-GOALS.md)
- [02-ARCHITECTURE-AND-SPECS.md](vision/02-ARCHITECTURE-AND-SPECS.md)
- [03-AGENT-RULES.md](vision/03-AGENT-RULES.md)
- [04-ROADMAP-AND-TESTS.md](vision/04-ROADMAP-AND-TESTS.md)
