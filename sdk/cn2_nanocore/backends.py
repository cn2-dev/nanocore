"""Pluggable backend command/HTTP builders for external inference engines and daemons."""

from dataclasses import dataclass


@dataclass(frozen=True)
class BackendSpec:
    name: str
    binary: str
    default_flags: tuple[str, ...]
    description: str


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
    "daemon": BackendSpec(
        name="daemon",
        binary="/bin/sh",
        default_flags=("-c",),
        description="Generic 24/7/365 bounded worker daemon",
    ),
}


def list_backends() -> list[BackendSpec]:
    return list(_BACKENDS.values())


def build_backend_command(
    backend_name: str,
    model_or_cmd: str,
    port: int = 8080,
    extra_flags: tuple[str, ...] = (),
) -> list[str]:
    if backend_name not in _BACKENDS:
        raise ValueError(f"Unknown backend: {backend_name}")
    spec = _BACKENDS[backend_name]
    cmd = [spec.binary, *spec.default_flags]
    if backend_name == "llama.cpp":
        cmd.extend(["-m", model_or_cmd, "--port", str(int(port))])
    elif backend_name == "bitnet.cpp":
        cmd.extend(["-m", model_or_cmd])
    elif backend_name == "airllm":
        cmd.extend(["--model", model_or_cmd])
    elif backend_name == "daemon":
        cmd.append(model_or_cmd)
    cmd.extend(extra_flags)
    return cmd
