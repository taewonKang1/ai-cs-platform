"""Model routing for internal agent tiers."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict

from app.core.config import settings


@dataclass(frozen=True)
class ModelRoute:
    """Resolved model route for an internal tier."""

    tier: str
    model: str
    reasoning_effort: str


class ModelRouter:
    """Hide provider model names behind internal CS workload tiers."""

    ROUTES: Dict[str, ModelRoute] = {
        "fast_low_cost": ModelRoute(
            "fast_low_cost",
            settings.openai_fast_model,
            "none",
        ),
        "balanced": ModelRoute("balanced", settings.openai_balanced_model, "none"),
        "premium_reasoning": ModelRoute(
            "premium_reasoning",
            settings.openai_premium_model,
            "low",
        ),
        "batch_low_cost": ModelRoute(
            "batch_low_cost",
            settings.openai_batch_model,
            "none",
        ),
    }

    def resolve(self, tier: str | None = None) -> ModelRoute:
        """Return the route for a tier, falling back to balanced."""
        if not tier:
            tier = "balanced"
        return self.ROUTES.get(tier, self.ROUTES["balanced"])
