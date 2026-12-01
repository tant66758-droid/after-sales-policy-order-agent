# Modified by tant66758-droid for the after-sales policy and order agent.
"""Conservative, fully offline token estimation and immutable budgets."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, model_validator

from decision_agent.token_estimation import (
    ConservativeCharacterTokenEstimator,
    TokenEstimator,
)

__all__ = ["ConservativeCharacterTokenEstimator", "TokenBudget", "TokenEstimator"]


class TokenBudget(BaseModel):
    """Immutable usable-token budget for one context-selection operation."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    max_tokens: int = Field(gt=0)
    reserved_tokens: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def _validate_reservation(self) -> TokenBudget:
        if self.reserved_tokens >= self.max_tokens:
            raise ValueError("reserved_tokens must be less than max_tokens")
        return self

    @property
    def available_tokens(self) -> int:
        """Return tokens available after the immutable reservation."""
        return self.max_tokens - self.reserved_tokens

    def can_fit(self, current_tokens: int, candidate_tokens: int) -> bool:
        """Return whether a non-negative candidate fits without mutating this budget."""
        if current_tokens < 0 or candidate_tokens < 0:
            raise ValueError("token counts must be non-negative")
        return current_tokens + candidate_tokens <= self.available_tokens
