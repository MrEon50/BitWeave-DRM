"""Discrete hit/trial observation aggregator and rule confidence tracker."""

from typing import Dict, List, Optional, Any
from bitweave_drm.core.rules import BitRule


class BitSatisfactionTracker:
    def __init__(self):
        self._rules: Dict[str, BitRule] = {}

    def register_rule(self, rule: BitRule) -> None:
        self._rules[rule.rid] = rule

    def observe(self, rule_id: str, field_idx: int, success: bool) -> None:
        """Records a hit or trial observation for a registered rule."""
        if rule_id not in self._rules:
            raise KeyError(f"Rule ID '{rule_id}' is not registered in tracker")
        self._rules[rule_id].record(field_idx, success)

    def get_confidence(self, rule_id: str) -> float:
        if rule_id not in self._rules:
            return 0.5
        return self._rules[rule_id].overall_confidence()

    def get_field_confidence(self, rule_id: str, field_idx: int) -> float:
        if rule_id not in self._rules:
            return 0.5
        return self._rules[rule_id].confidence(field_idx)

    def get_all_rates(self) -> Dict[str, float]:
        """Returns map of rule_id -> overall_confidence."""
        return {rid: r.overall_confidence() for rid, r in self._rules.items()}

    def get_lowest_confidence_field(self, rule_id: str) -> Optional[int]:
        """Finds field index with lowest confidence for a given rule."""
        if rule_id not in self._rules or not self._rules[rule_id].fields:
            return None
        rule = self._rules[rule_id]
        min_idx = 0
        min_conf = rule.confidence(0)
        for i in range(1, len(rule.fields)):
            c = rule.confidence(i)
            if c < min_conf:
                min_conf = c
                min_idx = i
        return min_idx

    def to_dict(self) -> Dict[str, Any]:
        return {
            "rules": {rid: r.to_dict() for rid, r in self._rules.items()}
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> 'BitSatisfactionTracker':
        tracker = cls()
        for rid, r_dict in d.get("rules", {}).items():
            rule = BitRule.from_dict(r_dict)
            tracker.register_rule(rule)
        return tracker
