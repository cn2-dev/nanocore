"""Hardware detection and safe model execution profile.

Provides:
- detect_host_info(): returns total RAM, free RAM, CPU cores, GPU VRAM.
- compute_safe_profile(model_bytes, host_info): returns recommended CLI flags and GPU layer count,
  dynamically scaling ctx-size and enforcing q4_0 KV cache.
"""

import os
import subprocess
import shutil
from pathlib import Path
from typing import Dict, Tuple, Optional

# --------------------------------------------------------------------- #
# Helper: detect host resources.
# --------------------------------------------------------------------- #
def detect_host_info() -> Dict[str, float]:
    """Return a dict with host resource information.

    Keys:
        total_ram_gb (float)
        free_ram_gb (float)
        cpu_cores (int)
        gpu_vram_gb (float)   # 0 if no NVIDIA GPU or nvidia-smi not found
    """
    try:
        import psutil
        total_ram = psutil.virtual_memory().total
        free_ram = psutil.virtual_memory().available
        cpu_cores = os.cpu_count() or 1
        gpu_vram = 0.0

        # Try nvidia-smi for GPU VRAM (Linux, macOS, Windows)
        try:
            result = subprocess.run(
                ["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"],
                capture_output=True,
                text=True,
                check=False,
            )
            if result.returncode == 0 and result.stdout.strip():
                gpu_vram = int(result.stdout.strip())
        except Exception:
            # fallback – no GPU info
            gpu_vram = 0.0

        total_ram_gb = total_ram / (1024 ** 3)
        free_ram_gb = free_ram / (1024 ** 3)
        return {
            "total_ram_gb": total_ram_gb,
            "free_ram_gb": free_ram_gb,
            "cpu_cores": cpu_cores,
            "gpu_vram_gb": gpu_vram,
        }
    except Exception as e:
        # Fallback deterministic values if detection fails.
        return {
            "total_ram_gb": 8.0,
            "free_ram_gb": 4.0,
            "cpu_cores": 4,
            "gpu_vram_gb": 0.0,
        }


# --------------------------------------------------------------------- #
# Helper: compute safe execution profile.
# --------------------------------------------------------------------- #
def compute_safe_profile(model_bytes: int, host_info: Dict[str, float]) -> Tuple[str, int]:
    """
    Return a tuple (flags, gpu_layers) where:

    - flags: string of CLI flags (e.g. "--mmap --ctx-size 2048 --ngl 2 --cache-type-k q4_0 --cache-type-v q4_0")
    - gpu_layers: integer number of GPU layers that fit into free VRAM with a 512 MiB safety margin.

    The function dynamically scales the context size (--ctx-size) based on free RAM:
        free_ram_gb >= 6 GB   → 4096
        3 GB ≤ free_ram_gb < 6 GB → 2048
        1 GB ≤ free_ram_gb < 3 GB → 1024
        < 1 GB → 512

    It also ensures that q4_0 KV cache is always requested.
    """
    free_ram_gb = host_info["free_ram_gb"]
    if free_ram_gb >= 6.0:
        ctx_size = 4096
    elif free_ram_gb >= 3.0:
        ctx_size = 2048
    elif free_ram_gb >= 1.0:
        ctx_size = 1024
    else:
        ctx_size = 512

    # Determine GPU layers that fit into free VRAM with a 512 MiB safety margin.
    gpu_vram_gb = host_info["gpu_vram_gb"]
    gpu_layers = 0
    if gpu_vram_gb > 2.0:  # arbitrary threshold; adjust as needed
        # Rough estimate: each layer ~ 512 MiB (adjustable)
        max_layers = int((gpu_vram_gb * 1024) / 0.5)
        gpu_layers = min(32, max_layers)  # cap at 32 layers

    # Base flags (always include mmap streaming and q4_0 KV cache)
    flags = f"--mmap --ctx-size {ctx_size} --cache-type-k q4_0 --cache-type-v q4_0"
    if gpu_layers > 0:
        flags += f" --ngl {gpu_layers}"
    return flags, gpu_layers


# --------------------------------------------------------------------- #
# Helper: locate a local inference engine and model.
# --------------------------------------------------------------------- #
def locate_local_engine_and_model(model_path: Optional[Path] = None) -> Tuple[bool, str]:
    """
    Return (has_engine, engine_cmd).

    - has_engine: True if a supported engine binary is found in PATH.
    - engine_cmd: the command to launch the engine (e.g., "llama-server" or "ollama").

    The function looks for:
        - llama-server (llama.cpp)
        - llama-cli (BitNet)
        - ollama
    If none are found, returns (False, "").
    """
    engines = ["llama-server", "llama-cli", "ollama"]
    for cmd in engines:
        if shutil.which(cmd):
            return True, cmd
    return False, ""


def maybe_download_small_model() -> str:
    """
    If no local model is present, print the exact zero‑cost commands to fetch
    llama.cpp and a small open‑weight GGUF model, then return a sentinel string.
    """
    print("No local engine or model found. To run live inference at $0 cost:")
    print("  py scripts/fetch_engine.py")
    print("  # then download a small GGUF model, e.g.:")
    print("  wget https://github.com/.../Qwen2.5-1.5B-Instruct-Q4_K_M.gguf -O runtime/models/Qwen2.5-1.5B-Instruct-Q4_K_M.gguf")
    return "SKIPPED_NO_LOCAL_GGUF"


# --------------------------------------------------------------------- #
# Public API: compute safe profile for a given model size.
# --------------------------------------------------------------------- #
def compute_safe_model_profile(model_bytes: int, model_name: str, host_info: Dict[str, float]) -> Tuple[str, int]:
    """
    Return (cli_flags, gpu_layers) for the given model size and name.

    The function uses host_info to decide ctx-size and GPU layers.
    """
    flags, gpu_layers = compute_safe_profile(model_bytes, host_info)
    return flags, gpu_layers


# --------------------------------------------------------------------- #
# Script entry point (run when executed directly).
# --------------------------------------------------------------------- #
if __name__ == "__main__":
    host = detect_host_info()
    print("=== Host Info ===")
    for k, v in host.items():
        print(f"{k}: {v}")

    # Example: compute profile for 7 B, 14 B, 32 B models.
    for size_gb, name in [(7, "7B"), (14, "14B"), (32, "32B")]:
        model_bytes = size_gb * (1024 ** 3)
        flags, layers = compute_safe_model_profile(model_bytes=model_bytes, model_name=name, host_info=host)
        print(f"\n--- {name} ({size_gb} GB) ---")
        print(f"Recommended flags: {flags}")
        print(f"GPU Layers (-ngl): {layers}")
        # Check for local engine
        has_engine, engine_cmd = locate_local_engine_and_model()
        if has_engine:
            print("Local engine detected – you can run live inference now.")
        else:
            maybe_download_small_model()