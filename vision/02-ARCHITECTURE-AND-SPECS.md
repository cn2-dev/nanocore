# 02 — Architecture and Specifications

## 4-Layer Deterministic Boundary (Law 24)

```text
+-------------------------------------------------------------------+
| Layer 4: Full-Stack Interface (CLI / Python stdlib ctypes SDK)    |
+-------------------------------------------------------------------+
| Layer 3: AI & Agent Layer (Adaptive Tiered LLM Router)            |
+-------------------------------------------------------------------+
| Layer 2: Deterministic Core (Memory Governor, Scale-to-Zero,      |
|          int64 Metering, RLIMIT_AS Ceilings)                      |
+-------------------------------------------------------------------+
| Layer 1: Compute & Data (mmap NVMe/SSD Streaming, 64B-Aligned     |
|          Ring Buffer, GGUF / llama.cpp Wrapper)                   |
+-------------------------------------------------------------------+
```

**Boundary Rule:** Layer 3 (AI & Agent Layer) may request model tiers or routing paths, but Layer 2 (Deterministic Core) enforces hard memory ceilings and `int64` budget limits. Layer 3 can never bypass Layer 2.

## Exact C11 ABI (`include/cn2_nanocore.h`)

All public symbols use the `cn2_` prefix and fixed-width integer types (`int64_t`, `uint64_t`, `uint32_t`, `int32_t`).

```c
#ifndef CN2_NANOCORE_H
#define CN2_NANOCORE_H

#include <stdint.h>
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
    CN2_OK = 0,
    CN2_ERR_INVALID_ARG = -1,
    CN2_ERR_OOM_CEILING = -2,
    CN2_ERR_BUDGET_EXHAUSTED = -3,
    CN2_ERR_RING_FULL = -4,
    CN2_ERR_RING_EMPTY = -5,
    CN2_ERR_MMAP_FAILED = -6,
    CN2_ERR_RLIMIT_FAILED = -7,
    CN2_ERR_OVERFLOW = -8
} cn2_status_t;

typedef struct {
    int64_t max_rss_bytes;
    int64_t max_as_bytes;
    int64_t budget_microcredits;
    int64_t idle_timeout_ms;
} cn2_config_t;

typedef struct {
    int64_t cpu_us;
    int64_t peak_rss_bytes;
    int64_t tokens_in;
    int64_t tokens_out;
    int64_t microcredits_spent;
} cn2_meter_t;

typedef struct cn2_governor cn2_governor_t;
typedef struct cn2_ring cn2_ring_t;

/* Governor lifecycle & metering */
cn2_status_t cn2_governor_create(const cn2_config_t *cfg, cn2_governor_t **out);
void         cn2_governor_destroy(cn2_governor_t *gov);
cn2_status_t cn2_governor_apply_rlimit(const cn2_governor_t *gov);
cn2_status_t cn2_governor_record_usage(cn2_governor_t *gov,
                                       int64_t cpu_us,
                                       int64_t rss_bytes,
                                       int64_t tokens_in,
                                       int64_t tokens_out,
                                       int64_t microcredits);
cn2_status_t cn2_governor_get_meter(const cn2_governor_t *gov, cn2_meter_t *out);

/* 64-byte cache-line aligned mmap ring buffer */
cn2_status_t cn2_ring_create(size_t capacity_bytes, cn2_ring_t **out);
void         cn2_ring_destroy(cn2_ring_t *ring);
cn2_status_t cn2_ring_push(cn2_ring_t *ring, const void *data, size_t len);
cn2_status_t cn2_ring_pop(cn2_ring_t *ring, void *out_buf, size_t buf_cap, size_t *out_len);

#ifdef __cplusplus
}
#endif

#endif /* CN2_NANOCORE_H */
```

## 64-Byte Cache-Line Aligned `mmap` Ring Buffer Layout
- **Alignment:** Producer (`head`) and consumer (`tail`) indices are padded to 64-byte cache lines (`_Alignas(64)`) to prevent false sharing.
- **Backing:** Allocated via anonymous `mmap` (or `VirtualAlloc` on Windows dev builds with identical semantics) with capacity rounded up to a power of two / page boundary.
- **Footprint:** Core ring + governor metadata stays strictly under 15 MB.

## Explicit Architectural Trade-Offs
1. **Latency vs. Memory (`mmap` Streaming):**
   - Streaming GGUF layers from NVMe/SSD via `mmap` trades higher per-token latency on cold pages for bounded RSS well below 6 GB (or 1 GB on micro VMs).
2. **Cold-Start vs. Zero-Idle RAM (Scale-to-Zero):**
   - Hibernating idle workers frees resident model pages to 0 MB idle inference RAM, trading a deterministic cold-start wake latency on the next socket request.

## Fail-Closed Recovery Protocols
- **Budget Exhaustion:** Any operation that would exceed `budget_microcredits` returns `CN2_ERR_BUDGET_EXHAUSTED` before execution.
- **Memory Ceiling:** Exceeding `max_rss_bytes` or `max_as_bytes` triggers `CN2_ERR_OOM_CEILING` and rejects new allocations.
- **Integer Overflow:** All `int64_t` additions/multiplications check for overflow before mutating state and return `CN2_ERR_OVERFLOW`.

## Pluggable Backend Adapter Layer (`sdk/cn2_nanocore/backends.py`)
- External inference engines (`ggml-org/llama.cpp`, `microsoft/BitNet`, `lyogavin/airllm`) and generic 24/7 daemons are never vendored into `core/`.
- They are launched as isolated worker processes under Layer 2 `RLIMIT_AS` ceilings and `int64` budget metering, with pinned flags in `runtime/manifest.lock`.
