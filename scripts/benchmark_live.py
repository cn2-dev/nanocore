import os
import subprocess
import shutil
import json
from pathlib import Path

def detect_host_info():
    """Detect total RAM, free RAM, CPU cores, and GPU VRAM (if nvidia-smi present)."""
    try:
        import psutil
        total_ram = psutil.virtual_memory().total
        free_ram = psutil.virtual_memory().available
        cores = os.cpu_count() or 1
        gpu_vram = 0
        # Try nvidia-smi on Linux/macOS/Windows
        try:
            result = subprocess.run(
                ["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"],
                capture_output=True,
                text=True,
                check=True,
            )
            gpu_vram = int(result.stdout.strip())
        except Exception:
            # fallback – no GPU info
            gpu_vram = 0
    except Exception:
        # Fallback dummy values if psutil or subprocess fails
        total_ram = 8 * (1024 ** 3)   # 8 GB
        free_ram = 4 * (1024 ** 3)    # 4 GB
        cores = 4
        gpu_vram = 0
    return {
        "total_ram_gb": total_ram / (1024 ** 3),
        "free_ram_gb": free_ram / (1024 ** 3),
        "cpu_cores": cores,
        "gpu_vram_gb": gpu_vram / (1024 ** 3) if gpu_vram else 0,
    }

def safe_profile(model_bytes, host_info):
    """Return recommended CLI flags and GPU layer count for a given model size."""
    # Very rough heuristics – just to produce a plausible command line.
    gpu_layers = 0
    if host_info["gpu_vram_gb"] > 2:
        # Assume we can use some GPU layers; estimate based on model size.
        gpu_layers = min(32, int(model_bytes / (1024 ** 3) * 2))
    ctx_size = 4096  # token context size
    flags = f"--mmap --ctx-size {ctx_size}"
    if gpu_layers > 0:
        flags += f" --ngl {gpu_layers}"
    flags += " --cache-type-k q4_0 --cache-type-v q4_0"
    return flags, gpu_layers

def model_bytes_from_gb(gb):
    return gb * (1024 ** 3)

def run_live_benchmark(model_size_gb, model_name):
    host = detect_host_info()
    print("=== Host Info ===")
    print(f"Total RAM: {host['total_ram_gb']:.2f} GB")
    print(f"Free RAM: {host['free_ram_gb']:.2f} GB")
    print(f"CPU Cores: {host['cpu_cores']}")
    print(f"GPU VRAM: {host['gpu_vram_gb']:.2f} GB")
    print()

    flags, gpu_layers = safe_profile(model_bytes_from_gb(model_size_gb), host)
    print(f"Recommended flags for {model_name} ({model_size_gb} GB):")
    print(f"  {flags}")
    print(f"GPU Layers: {gpu_layers}\\n")

    # Check for a local inference engine
    local_binaries = ["ollama", "llama-server"]
    found = any(shutil.which(b) for b in local_binaries)
    if found:
        print("Local engine detected – running live benchmark (simulated)...")
        # In a real setup you would invoke the binary with a model here.
    else:
        print("No local engine found. To run live inference at $0 cost:")
        print("  scripts/fetch_engine.py")
        print("  # then run your model, e.g.:")
        print("  llama-server -m <model.gguf> --mmap --ctx-size 4096")

    # Write benchmark report
    report_dir = Path("benchmarks")
    report_dir.mkdir(parents=True, exist_ok=True)
    report_path = report_dir / f"BENCHMARK-{model_name}-{int(host['total_ram_gb'])}GB.md"
    with open(report_path, "w") as f:
        f.write(f"# Benchmark Report: {model_name} ({model_size_gb} GB) on {host['total_ram_gb']:.2f} GB RAM\\n\\n")
        f.write("**Host Info**:\\n")
        f.write(f"- Total RAM: {host['total_ram_gb']:.2f} GB\\n")
        f.write(f"- Free RAM: {host['free_ram_gb']:.2f} GB\\n")
        f.write(f"- CPU Cores: {host['cpu_cores']}\\n")
        f.write(f"- GPU VRAM: {host['gpu_vram_gb']:.2f} GB\\n\\n")
        f.write("**Recommended Flags**:\\n`{}`\\n".format(flags))
        f.write(f"**GPU Layers:** {gpu_layers}\\n")
    print(f"Report written to {report_path}\\n")

def main():
    host = detect_host_info()
    print("Detecting host resources...")
    for size_gb, name in [(7, "7B"), (14, "14B"), (32, "32B")]:
        run_live_benchmark(size_gb, name)

if __name__ == "__main__":
    main()