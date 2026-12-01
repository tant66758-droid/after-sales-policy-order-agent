"""Shared offline token estimation contracts."""

from __future__ import annotations

import math
from typing import Protocol


class TokenEstimator(Protocol):
    """Estimate tokens for text without requiring a model provider."""

    def estimate(self, text: str) -> int:
        """Return a deterministic non-negative token estimate."""


class ConservativeCharacterTokenEstimator:
    """Estimate tokens conservatively without claiming model-tokenizer precision.

    ASCII characters are counted at four characters per token and non-ASCII
    characters at one character per token, then the total is rounded up.
    """

    def estimate(self, text: str) -> int:
        """Return a deterministic estimate without loading a tokenizer or model."""
        if not text:
            return 0
        ascii_count = sum(character.isascii() for character in text)
        non_ascii_count = len(text) - ascii_count
        return max(1, math.ceil(ascii_count / 4 + non_ascii_count))
