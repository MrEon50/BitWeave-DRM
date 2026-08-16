"""BitRule container with discrete hits/trials tracking and operator support."""

from collections import defaultdict, deque
from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Any, Optional, Union

# Predicate / Comparison Operator Constants
OP_EQ = "eq"        # (context & mask) == expected
OP_LTE = "lte"      # (context & mask) <= expected
OP_GTE = "gte"      # (context & mask) >= expected
OP_NE = "ne"        # (context & mask) != expected
OP_ALL = "all"      # (context & mask) == mask (all mask bits set)
OP_ANY = "any"      # (context & mask) != 0    (any mask bit set)

VALID_OPERATORS = frozenset({OP_EQ, OP_LTE, OP_GTE, OP_NE, OP_ALL, OP_ANY})


@dataclass
class BitRule:
    rid: str
    fields: List[Union[Tuple[int, int], Tuple[int, int, str]]]  # List of (mask, expected) or (mask, expected, op)
    polarity: int = 0                                           # -1: protect, 0: neutral, +1: expand
    field_hits: Dict[int, int] = field(default_factory=lambda: defaultdict(int))
    field_trials: Dict[int, int] = field(default_factory=lambda: defaultdict(int))
    satisfaction_window: deque = field(default_factory=lambda: deque(maxlen=128))

    def __post_init__(self):
        if self.polarity not in (-1, 0, 1):
            raise ValueError(f"Polarity must be -1, 0, or 1, got {self.polarity}")

    def record(self, field_idx: int, success: bool) -> None:
        """Records an observation hit/trial for a specific field index."""
        self.field_trials[field_idx] += 1
        if success:
            self.field_hits[field_idx] += 1
        self.satisfaction_window.append((field_idx, 1 if success else 0))

    def confidence(self, field_idx: int) -> float:
        """Returns hits/trials for a specific field index, or 0.5 default if zero trials."""
        trials = self.field_trials.get(field_idx, 0)
        if trials == 0:
            return 0.5
        return self.field_hits.get(field_idx, 0) / trials

    def windowed_confidence(self, field_idx: Optional[int] = None) -> float:
        """Returns confidence calculated strictly over the sliding satisfaction window."""
        if not self.satisfaction_window:
            return 0.5
        
        if field_idx is not None:
            entries = [succ for f_idx, succ in self.satisfaction_window if f_idx == field_idx]
            if not entries:
                return 0.5
            return sum(entries) / len(entries)
        
        return sum(succ for _, succ in self.satisfaction_window) / len(self.satisfaction_window)

    def overall_confidence(self) -> float:
        """Average confidence across all tracked fields."""
        if not self.fields:
            return 0.5
        confidences = [self.confidence(i) for i in range(len(self.fields))]
        return sum(confidences) / len(confidences)

    def is_active(self, min_trials: int = 1) -> bool:
        """Checks if the rule has reached minimum trials threshold across any field."""
        return any(trials >= min_trials for trials in self.field_trials.values())

    def reset_statistics(self, field_idx: Optional[int] = None) -> None:
        """Clears hits/trials counters and satisfaction window for one or all fields."""
        if field_idx is None:
            self.field_hits.clear()
            self.field_trials.clear()
            self.satisfaction_window.clear()
        else:
            self.field_hits.pop(field_idx, None)
            self.field_trials.pop(field_idx, None)
            self.satisfaction_window = deque(
                [(idx, succ) for idx, succ in self.satisfaction_window if idx != field_idx],
                maxlen=128
            )

    def decay_statistics(self, factor: float = 0.5, field_idx: Optional[int] = None) -> None:
        """Scales down historical hits/trials to allow adaptive recovery from stagnation."""
        if field_idx is None:
            for k in list(self.field_trials.keys()):
                self.field_trials[k] = int(self.field_trials[k] * factor)
                self.field_hits[k] = int(self.field_hits[k] * factor)
        else:
            if field_idx in self.field_trials:
                self.field_trials[field_idx] = int(self.field_trials[field_idx] * factor)
                self.field_hits[field_idx] = int(self.field_hits[field_idx] * factor)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "rid": self.rid,
            "fields": [list(f) for f in self.fields],
            "polarity": self.polarity,
            "field_hits": dict(self.field_hits),
            "field_trials": dict(self.field_trials),
            "satisfaction_window": list(self.satisfaction_window)
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> 'BitRule':
        hits = defaultdict(int, {int(k): v for k, v in d.get("field_hits", {}).items()})
        trials = defaultdict(int, {int(k): v for k, v in d.get("field_trials", {}).items()})
        win = deque(d.get("satisfaction_window", []), maxlen=128)
        fields = [tuple(f) for f in d["fields"]]

        rule = cls(
            rid=d["rid"],
            fields=fields,
            polarity=d.get("polarity", 0)
        )
        rule.field_hits = hits
        rule.field_trials = trials
        rule.satisfaction_window = win
        return rule
