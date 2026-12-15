"""Layer 3 Adaptive Tiered LLM Router bounded by Layer 2 C11 int64 budget."""

from dataclasses import dataclass
from .ffi import NanocoreError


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
    ) -> None:
        self.tiny_cost = int(tiny_cost)
        self.medium_cost = int(medium_cost)
        self.large_cost = int(large_cost)

    def route(self, prompt_tokens: int, remaining_microcredits: int) -> RouteDecision:
        if prompt_tokens < 0 or remaining_microcredits < 0:
            raise NanocoreError(-1, "negative routing input")

        if remaining_microcredits < self.tiny_cost:
            raise NanocoreError(-3, "budget exhausted for all tiers")

        if prompt_tokens <= 256 or remaining_microcredits < self.medium_cost:
            return RouteDecision(tier="tiny", backend="bitnet.cpp", estimated_microcredits=self.tiny_cost)

        if prompt_tokens <= 2048 or remaining_microcredits < self.large_cost:
            return RouteDecision(tier="medium", backend="llama.cpp", estimated_microcredits=self.medium_cost)

        return RouteDecision(tier="large", backend="airllm", estimated_microcredits=self.large_cost)
