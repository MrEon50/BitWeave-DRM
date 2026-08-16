"""Deterministic LCG (Linear Congruential Generator) PRNG for reproducible XOR perturbations."""

from typing import Dict, Any


class DeterministicLCG:
    """Linear Congruential Generator using Numerical Recipes constants."""
    
    def __init__(self, seed: int = 42):
        self.state = seed & 0xFFFFFFFF
        self._a = 1664525
        self._c = 1013904223
        self._m = 2**32

    def next_int(self) -> int:
        """Generates next 32-bit pseudo-random unsigned integer."""
        self.state = (self._a * self.state + self._c) % self._m
        return self.state

    def next_mask(self, width: int) -> int:
        """Generates a random bit mask bounded by specified width."""
        raw = self.next_int()
        mask_max = (1 << width) - 1
        return raw & mask_max

    def get_state(self) -> int:
        return self.state

    def set_state(self, state: int) -> None:
        self.state = state & 0xFFFFFFFF

    def to_dict(self) -> Dict[str, Any]:
        return {"state": self.state}

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> 'DeterministicLCG':
        lcg = cls(seed=d.get("state", 42))
        return lcg
