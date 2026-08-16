"""Shannon entropy monitor for rule satisfaction stagnation detection and emergency revival."""

import math
from collections import deque
from typing import Dict, List, Any
from bitweave_drm.core.rules import BitRule
from bitweave_drm.adaptive.chaos import DeterministicLCG
from bitweave_drm.adaptive.tracker import BitSatisfactionTracker


class EntropyMonitor:
    def __init__(self, stagnation_threshold: float = 0.35, stagnation_cycles: int = 15):
        self._threshold = stagnation_threshold
        self._required_cycles = stagnation_cycles
        self._low_entropy_streak: int = 0
        self._entropy_history: deque = deque(maxlen=256)

    def compute_entropy(self, satisfaction_rates: Dict[str, float]) -> float:
        """
        Computes normalized Shannon entropy H over rule satisfaction rates.
        H = -Σ [ p log2(p) + (1-p) log2(1-p) ] normalized to [0.0, 1.0].
        """
        if not satisfaction_rates:
            return 1.0

        total_entropy = 0.0
        count = 0

        for p in satisfaction_rates.values():
            # Clamp p to avoid log(0)
            p_clamped = max(0.0001, min(0.9999, p))
            h_i = -(p_clamped * math.log2(p_clamped) + (1.0 - p_clamped) * math.log2(1.0 - p_clamped))
            total_entropy += h_i
            count += 1

        if count == 0:
            return 1.0
        
        # Average per-rule entropy (each binary trial max entropy is 1.0 bit)
        return total_entropy / count

    def observe_cycle(self, tracker: BitSatisfactionTracker) -> bool:
        """
        Calculates entropy for current cycle, updates streak.
        Returns True if stagnation threshold met (low entropy streak reached required cycles).
        """
        rates = tracker.get_all_rates()
        h = self.compute_entropy(rates)
        self._entropy_history.append(h)

        if h < self._threshold:
            self._low_entropy_streak += 1
        else:
            self._low_entropy_streak = 0

        return self._low_entropy_streak >= self._required_cycles

    def emergency_revive(self, rules: List[BitRule], lcg: DeterministicLCG) -> List[str]:
        """
        Performs emergency revival by applying XOR masks to all rules and resetting statistics.
        Resets streak counter. Returns list of revived rule IDs.
        """
        revived_rids = []
        for r in rules:
            if r.fields:
                revived_rids.append(r.rid)
                new_fields = []
                for field_spec in r.fields:
                    if len(field_spec) == 3:
                        mask, expected, op = field_spec
                    else:
                        mask, expected = field_spec
                        op = "eq"
                    mask_width = mask.bit_length()
                    xor_mask = lcg.next_mask(mask_width)
                    new_expected = (expected ^ xor_mask) & mask
                    if len(field_spec) == 3:
                        new_fields.append((mask, new_expected, op))
                    else:
                        new_fields.append((mask, new_expected))
                r.fields = new_fields
                r.reset_statistics()

        self._low_entropy_streak = 0
        return revived_rids

    def get_entropy_history(self) -> List[float]:
        return list(self._entropy_history)

    def get_streak(self) -> int:
        return self._low_entropy_streak

    def to_dict(self) -> Dict[str, Any]:
        return {
            "stagnation_threshold": self._threshold,
            "stagnation_cycles": self._required_cycles,
            "low_entropy_streak": self._low_entropy_streak,
            "entropy_history": list(self._entropy_history)
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> 'EntropyMonitor':
        em = cls(
            stagnation_threshold=d.get("stagnation_threshold", 0.35),
            stagnation_cycles=d.get("stagnation_cycles", 15)
        )
        em._low_entropy_streak = d.get("low_entropy_streak", 0)
        em._entropy_history = deque(d.get("entropy_history", []), maxlen=256)
        return em
