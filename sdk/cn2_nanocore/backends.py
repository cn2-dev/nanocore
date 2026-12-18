"""Pluggable backend command/HTTP builders for external inference engines and daemons."""

import os
import shutil
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class BackendSpec:
    name: str
    binary: str
    default_flags: tuple[str, ...]
    description: str


class StrataBackend:
    """Adapter for Niko1221/Strata pluggable high-performance inference engine."""

    @staticmethod
    def detect_binary() -> str | None:
        bin_path = shutil.which("strata")
        if bin_path:
            return bin_path
        for candidate in (
            Path("runtime/engines/strata/strata"),
            Path("runtime/engines/strata/strata.exe"),
            Path("runtime/engines/strata/bin/strata"),
            Path("runtime/engines/strata/bin/strata.exe"),
        ):
            if candidate.exists():
                return str(candidate.resolve())
        return None

    @staticmethod
    def install_hint() -> str:
        return (
            "To install Niko1221/Strata ($0 install):\n"
            "  Linux/macOS: curl -sSL https://raw.githubusercontent.com/Niko1221/Strata/main/install.sh | bash\n"
            "  Windows:     powershell -c \"irm https://raw.githubusercontent.com/Niko1221/Strata/main/install.ps1 | iex\""
        )


_BACKENDS: dict[str, BackendSpec] = {
    "llama.cpp": BackendSpec(
        name="llama.cpp",
        binary="llama-server",
        default_flags=("--mmap", "-ngl", "0", "--ctx-size", "4096"),
        description="ggml-org/llama.cpp NVMe mmap layer streaming server",
    ),
    "bitnet.cpp": BackendSpec(
        name="bitnet.cpp",
        binary="llama-cli",
        default_flags=("-t", "4", "-b", "1", "--ctx-size", "2048"),
        description="microsoft/BitNet 1.58-bit ternary CPU inference",
    ),
    "airllm": BackendSpec(
        name="airllm",
        binary="python3",
        default_flags=("-m", "airllm", "--compression", "4bit"),
        description="lyogavin/airllm layer-by-layer NVMe streaming",
    ),
    "strata": BackendSpec(
        name="strata",
        binary="strata",
        default_flags=("--port",),
        description="Niko1221/Strata high-performance LLM engine",
    ),
    "daemon": BackendSpec(
        name="daemon",
        binary="/bin/sh",
        default_flags=("-c",),
        description="Generic 24/7/365 bounded worker daemon",
    ),
}


def list_backends() -> list[BackendSpec]:
    return list(_BACKENDS.values())


def normalize_backend_name(name: str) -> str:
    mapping = {
        "llama_cpp": "llama.cpp",
        "bitnet": "bitnet.cpp",
        "strata": "strata",
    }
    return mapping.get(name.lower(), name.lower())


def build_backend_command(
    backend_name: str,
    model_or_cmd: str,
    port: int = 8080,
    extra_flags: tuple[str, ...] = (),
) -> list[str]:
    b_name = normalize_backend_name(backend_name)
    if b_name not in _BACKENDS:
        raise ValueError(f"Unknown backend: {backend_name}")
    spec = _BACKENDS[b_name]

    if b_name == "strata":
        binary = StrataBackend.detect_binary() or spec.binary
        cmd = [binary, model_or_cmd, "--port", str(int(port))]
    elif b_name == "llama.cpp":
        cmd = [spec.binary, *spec.default_flags, "-m", model_or_cmd, "--port", str(int(port))]
    elif b_name == "bitnet.cpp":
        cmd = [spec.binary, *spec.default_flags, "-m", model_or_cmd]
    elif b_name == "airllm":
        cmd = [spec.binary, *spec.default_flags, "--model", model_or_cmd]
    elif b_name == "daemon":
        cmd = [spec.binary, *spec.default_flags, model_or_cmd]
    else:
        cmd = [spec.binary, *spec.default_flags]

    cmd.extend(extra_flags)
    return cmd
