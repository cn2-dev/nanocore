## Explicit Architectural Trade-Offs
1. **Latency vs. Memory (`mmap` Streaming):**
   - Streaming GGUF layers from NVMe/SSD via `mmap` trades higher per-token latency on cold pages for bounded RSS well below 6 GB (or 1 GB on micro VMs).
2. **Cold-Start vs. Zero-Idle RAM (Scale-to-Zero):**
   - Hibernating idle workers frees resident model pages to 0 MB idle inference RAM, trading a deterministic cold-start wake latency on the next socket request.
3. **Memory Ceiling Implementation Trade-Off:**
   - On Linux, when cgroup v2 (`memory.max` + `memory.swap.max`) or systemd-run with `MemoryMax`/`MemorySwapMax=0` is available, the governor skips `RLIMIT_AS` enforcement, allowing unlimited virtual address space while physical RSS remains capped by cgroup limits. This avoids `ENOMEM` failures for large mmap‑streamed models while still protecting the host from runaway memory consumption. When cgroup v2 is unavailable, `RLIMIT_AS` is applied as an explicit fallback, documented as `strict_virtual_cap=1` in configuration.
4. **Cold-Start vs. Zero-Idle RAM (Scale-to-Zero):**
   - Hibernating idle workers frees resident model pages to 0 MB idle inference RAM, trading a deterministic cold-start wake latency on the next socket request.
5. **Pluggable Backend Adapter Layer (`sdk/cn2_nanocore/backends.py`):**
   - External inference engines (`ggml-org/llama.cpp`, `microsoft/BitNet`, `lyogavin/airllm`) and generic 24/7 daemons are never vendored into `core/`.
   - They are launched as isolated worker processes under Layer 2 `RLIMIT_AS` ceilings and `int64` budget metering, with pinned flags in `runtime/manifest.lock`.