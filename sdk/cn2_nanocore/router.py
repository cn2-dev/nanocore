"""Layer 3 Adaptive Tiered LLM Router bounded by Layer 2 C11 int64 budget."""

from dataclasses import dataclass
from .ffi import NanocoreError
from .backends import StrataBackend, normalize_backend_name


@dataclass(frozen=True)
class RouteDecision:
    tier: str
    backend: str
    estimated_microcredits: int


class TieredRouter:
    """Selects tiny/medium/large model tiers without ever exceeding Layer 2 budget."""

    def __init__(
        self,
        tiny_cost: int = 100,
        medium_cost: int = 500,
        large_cost: int = 2000,
        backend_preference: str = "auto",
    ) -> None:
        self.tiny_cost = int(tiny_cost)
        self.medium_cost = int(medium_cost)
        self.large_cost = int(large_cost)
        self.backend_preference = backend_preference

    def route(self, prompt_tokens: int, remaining_microcredits: int) -> RouteDecision:
        if prompt_tokens < 0 or remaining_microcredits < 0:
            raise NanocoreError(-1, "negative routing input")

        if remaining_microcredits < self.tiny_cost:
            raise NanocoreError(-3, "budget exhausted for all tiers")

        chosen_backend = "bitnet.cpp"
        if self.backend_preference != "auto":
            chosen_backend = normalize_backend_name(self.backend_preference)
        else:
            if StrataBackend.detect_binary():
                chosen_backend = "strata"

        if prompt_tokens <= 256 or remaining_microcredits < self.medium_cost:
            backend = chosen_backend if chosen_backend in ("bitnet.cpp", "strata") else "bitnet.cpp"
            return RouteDecision(tier="tiny", backend=backend, estimated_microcredits=self.tiny_cost)

        if prompt_tokens <= 2048 or remaining_microcredits < self.large_cost:
            backend = chosen_backend if chosen_backend in ("llama.cpp", "strata") else "llama.cpp"
            return RouteDecision(tier="medium", backend=backend, estimated_microcredits=self.medium_cost)

        backend = chosen_backend if chosen_backend in ("airllm", "strata") else "airllm"
        return RouteDecision(tier="large", backend=backend, estimated_microcredits=self.large_cost)
