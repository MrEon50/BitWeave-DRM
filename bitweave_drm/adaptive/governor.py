"""Discrete governor for balancing rule expansion vs protection polarities."""

from collections import deque
from typing import Dict, List, Any
from bitweave_drm.core.rules import BitRule
from bitweave_drm.adaptive.chaos import DeterministicLCG
from bitweave_drm.adaptive.tracker import BitSatisfactionTracker


class BitGovernor:
    def __init__(self, phi_threshold: float = 0.6, lcg_seed: int = 42):
        self._phi_threshold = phi_threshold
        self._lcg = DeterministicLCG(lcg_seed)
        self._history: deque = deque(maxlen=256)
        self._perturbation_log: List[Dict[str, Any]] = []

    def compute_phi(self, rules: List[BitRule]) -> float:
        """Calculates discrete harmony balance Φ = (active_expand - active_protect) / total_active."""
        active_rules = [r for r in rules if r.is_active()]
        if not active_rules:
            return 0.0
        
        expand_count = sum(1 for r in active_rules if r.polarity > 0)
        protect_count = sum(1 for r in active_rules if r.polarity < 0)
        total = len(active_rules)
        
        return (expand_count - protect_count) / total

    def balance(self, rules: List[BitRule], tracker: BitSatisfactionTracker, cycle: int = 0) -> List[str]:
        """
        Monitors Φ balance and applies XOR perturbation to dominant polarity rules when |Φ| > threshold.
        Returns list of perturbed rule IDs.
        """
        phi = self.compute_phi(rules)
        self._history.append(phi)
        perturbed_rids = []

        if abs(phi) > self._phi_threshold:
            # Dominant polarity: +1 if phi > threshold else -1
            dominant_polarity = 1 if phi > 0 else -1
            candidate_rules = [r for r in rules if r.polarity == dominant_polarity and r.fields]

            if candidate_rules:
                # Find rule with lowest overall confidence
                target_rule = min(candidate_rules, key=lambda r: tracker.get_confidence(r.rid))
                target_field_idx = tracker.get_lowest_confidence_field(target_rule.rid)
                
                if target_field_idx is not None:
                    field_spec = target_rule.fields[target_field_idx]
                    if len(field_spec) == 3:
                        orig_mask, orig_expected, orig_op = field_spec
                    else:
                        orig_mask, orig_expected = field_spec
                        orig_op = None
                    
                    # Generate XOR perturbation mask using LCG
                    # Width is estimated based on the mask size
                    mask_width = orig_mask.bit_length()
                    perturbation_mask = self._lcg.next_mask(mask_width)
                    
                    # Perturb expected value using XOR
                    new_expected = (orig_expected ^ perturbation_mask) & orig_mask
                    if orig_op is not None:
                        target_rule.fields[target_field_idx] = (orig_mask, new_expected, orig_op)
                    else:
                        target_rule.fields[target_field_idx] = (orig_mask, new_expected)
                    
                    target_rule.decay_statistics(factor=0.5, field_idx=target_field_idx)
                    
                    perturbed_rids.append(target_rule.rid)
                    self._perturbation_log.append({
                        "cycle": cycle,
                        "phi": phi,
                        "rule_id": target_rule.rid,
                        "field_idx": target_field_idx,
                        "old_expected": orig_expected,
                        "new_expected": new_expected,
                        "xor_mask": perturbation_mask
                    })

        return perturbed_rids

    def get_history(self) -> List[float]:
        return list(self._history)

    def get_perturbation_log(self) -> List[Dict[str, Any]]:
        return list(self._perturbation_log)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "phi_threshold": self._phi_threshold,
            "lcg": self._lcg.to_dict(),
            "history": list(self._history),
            "perturbation_log": self._perturbation_log
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> 'BitGovernor':
        gov = cls(
            phi_threshold=d.get("phi_threshold", 0.6),
            lcg_seed=42
        )
        if "lcg" in d:
            gov._lcg = DeterministicLCG.from_dict(d["lcg"])
        gov._history = deque(d.get("history", []), maxlen=256)
        gov._perturbation_log = d.get("perturbation_log", [])
        return gov
