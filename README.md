# `cn2-dev/nanocore`
![CI](https://github.com/cn2-dev/nanocore/actions/workflows/ci.yml/badge.svg) &nbsp; License: MIT &nbsp; Python 3.10+ &nbsp; C11  
**Value Prop:** Deterministic, scale‑to‑zero C11 runtime enabling 6 GB‑RAM laptops and 1 GB‑RAM micro‑VMs with exact `int64` metering.

## 3 Core Problems Solved
1. **Constrained‑Device AI Inference** – enable multi‑billion‑parameter GGUF models to run on devices with only 6 GB RAM (or low‑VRAM) by using quantization, mmap‑based streaming, and tiered LLM routing so the system never OOMs.  
2. **Micro‑VM 24/7/365 Reliability** – let heavy daemons and AI workers run inside tiny 1 GB RAM cloud VMs, using a sub‑15 MB C11 mmap ring‑buffer core and hard RLIMIT_AS ceilings for deterministic, crash‑free operation.  
3. **Zero‑Idle Waste & Exact Metering** – keep workers hibernated to near‑zero RAM via socket‑driven scale‑to‑zero, and account CPU time, peak RSS, and token usage with exact int64 math (no floating‑point), eliminating any idle waste.

## 4‑Layer Deterministic Architecture (Law 24)

```
Layer 1: Shared‑Memory Ring Buffer + SQLite WAL Ledger + llama.cpp / BitNet / airllm / Strata adapters
Layer 2: C11 Physical RSS / cgroup v2 (Linux) & Win32 Job Object Caps + Scale‑to‑Zero + int64 Metering
Layer 3: Hardware Auto‑Profiler + Dynamic --ctx-size + Complexity Router
Layer 4: ctypes FFI + NanoCoreClient + OpenAI‑compatible HTTP Proxy + CLI

## Pluggable Engine Architecture
`nanocore` acts as the deterministic control plane (enforcing RAM caps, scale-to-zero lifecycle hibernation, and exact `int64` usage metering/billing), while delegating model math to pluggable high-performance inference engines:
- **llama.cpp** (`ggml-org/llama.cpp`) – NVMe mmap layer streaming server.
- **BitNet** (`microsoft/BitNet`) – 1.58-bit ternary CPU inference.
- **AirLLM** (`lyogavin/airllm`) – layer-by-layer NVMe streaming.
- **Strata** (`Niko1221/Strata`) – high-performance pluggable inference engine.
```

## Quickstart — Run Big Local Models on Low‑End Laptops (6 GB–8 GB RAM)

1. **Build & verify C11 core + Python tests**  
   - Linux/macOS: `make verify`  
   - Windows: `build/test_core.exe` and `py -m pytest -v`

2. **Fetch upstream `llama-server` binary (free)**  
   `py scripts/fetch_engine.py`

3. **Download/place a quantized `.gguf` model in `runtime/models/`**  
   Examples:  
   - `Qwen2.5-3B-Instruct-Q4_K_M`  
   - `Qwen2.5-7B-Instruct-Q4_K_M`  
   - `Qwen2.5-14B-Instruct-Q4_K_M`  
   - `Qwen2.5-32B-Instruct-IQ4_XS`

4. **Run live smoke test and benchmark**  
   `py scripts/run_live_model_test.py`  
   `py scripts/benchmark_live.py`

### Hardware Auto‑Tuner Profile Table (benchmarks/BENCHMARK‑REPORT.md)

| Model | Recommended `--mmap` | `--ctx-size` (MB) | KV Cache (K) | KV Cache (V) |
|-------|----------------------|-------------------|--------------|--------------|
| 7B    | yes                  | 4096              | q4_0         | q4_0         |
| 14B   | yes                  | 4096              | q4_0         | q4_0         |
| 32B   | yes                  | 4096              | q4_0         | q4_0         |

## 24/7 Deployment on Tiny Cloud Servers (1 GB Micro VMs) & Low Monthly Bills

- **Physical RSS caps** – on Linux use `cgroup v2` or `systemd-run --scope -p MemoryMax=...` instead of `RLIMIT_AS`; this prevents `mmap` from hitting false `ENOMEM` and keeps memory usage bounded to actual RAM.  
- **Zero‑idle worker hibernation** – `ScaleToZeroWorker` sockets cause workers to release RAM when idle, allowing a 1 GB VM to stay active 24/7 with minimal cost.  
- **OpenAI‑compatible proxy** – endpoints `POST /v1/chat/completions`, `GET /v1/models`, `GET /v1/usage` let any client integrate without code changes.  
- **Low bills** – by hibernating idle workers and using `PersistentUsageLedger` (`export_billing_json(tenant_id)`) you can meter usage per tenant and keep monthly fees at $0–$10 on small VPS instances.

## Drop‑In Python Integration (`NanoCoreClient`)

```python
from sdk.cn2_nanocore.client import NanoCoreClient
client = NanoCoreClient(max_rss_bytes=6*1024*1024)
client.run_daemon(lambda: None)   # idle workers hibernate
result = client.infer({"prompt": "Hello"})
print(result, client.usage_report())
```

## Honest Limits & Engineering Trade‑Offs (Law 25)

- **SSD `mmap` throughput vs. memory safety** – typical 3–6 tokens/s for models that exceed RAM; limited by disk I/O and page‑fault overhead, but guarantees no OOM.  
- **Cold‑start wake latency vs. zero‑idle RAM** – workers may resume in seconds after hibernation, but idle RAM is near‑zero, minimizing ongoing cost.  
- **Zero‑float `int64` accounting** – all resource metrics use signed 64‑bit integers, guaranteeing exact metering without floating‑point drift.

## Commit & Push

1. Verify `README.md` contains no secrets or private paths.  
2. Stage `README.md` (`git add README.md`).  
3. Commit with message `docs(readme): add live GGUF quickstart, hardware profiles, scale-to-zero VPS guide, and billing integration`.  
4. Push to `origin main` (`git push origin main`).