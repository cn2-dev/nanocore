# `cn2-dev/nanocore`

Drop-in, embeddable C11 + zero-dependency Python runtime for deterministic memory governance, scale-to-zero lifecycle management, and exact `int64` resource metering.

## 3 Core Problems Solved
1. **Constrained-Device AI Inference:** Run multi-billion-parameter open-weight GGUF models on 6 GB RAM / low-VRAM devices without OOM crashes via quantization, `mmap` NVMe/SSD layer streaming, and tiered routing.
2. **Micro-VM 24/7/365 Reliability:** Run heavy daemons and AI workers inside 1 GB RAM cloud VMs using a sub-15 MB C11 `mmap` ring-buffer core and hard `RLIMIT_AS` ceilings.
3. **Zero-Idle Waste & Exact Metering:** Hibernates idle workers to near-zero RAM via socket/on-demand scale-to-zero and accounts for `cpu_us`, `peak_rss_bytes`, and tokens using exact `int64` math (zero floats).

## 4-Layer Deterministic Architecture (Law 24)
1. **Compute & Data:** `mmap` streaming, 64-byte cache-line aligned ring buffer, `llama.cpp`/GGUF wrapper.
2. **Deterministic Core:** C11 memory governor, `RLIMIT_AS` caps, scale-to-zero lifecycle, `int64` metering.
3. **AI & Agent Layer:** Adaptive tiered LLM routing (never overrides Layer 2 ceilings).
4. **Full-Stack Interface:** Zero-dependency Python stdlib (`ctypes`) FFI and CLI.

## Planned Module Layout
```text
nanocore/
├── AGENTS.md
├── README.md
├── Makefile
├── include/
│   └── cn2_nanocore.h
├── src/
│   ├── governor.c
│   └── ring.c
├── nanocore/
│   ├── __init__.py
│   ├── ffi.py
│   ├── supervisor.py
│   ├── router.py
│   └── cli.py
├── tests/
│   ├── test_core.c
│   ├── test_ffi.py
│   ├── test_supervisor.py
│   └── test_router.py
└── vision/
    ├── 01-VISION-AND-GOALS.md
    ├── 02-ARCHITECTURE-AND-SPECS.md
    ├── 03-AGENT-RULES.md
    └── 04-ROADMAP-AND-TESTS.md
```

See [vision/01-VISION-AND-GOALS.md](vision/01-VISION-AND-GOALS.md) and [AGENTS.md](AGENTS.md) for full specifications.
