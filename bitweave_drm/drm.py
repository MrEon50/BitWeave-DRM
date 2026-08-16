"""BitWeaveDRM — Unified High-Level Facade.

Combines BitMemory, BitSatisfactionTracker, BitGovernor, EntropyMonitor,
DeterministicLCG, and StateManager into a clean, simple, and self-contained API.
"""

import os
from typing import Dict, List, Optional, Union, Any

from bitweave_drm.core.bitword import BitWord
from bitweave_drm.core.rules import BitRule
from bitweave_drm.memory.memory import BitMemory
from bitweave_drm.adaptive.chaos import DeterministicLCG
from bitweave_drm.adaptive.tracker import BitSatisfactionTracker
from bitweave_drm.adaptive.governor import BitGovernor
from bitweave_drm.adaptive.entropy import EntropyMonitor
from bitweave_drm.persistence.state import StateManager


class BitWeaveDRM:
    """Unified controller and simulation runtime for BitWeave DRM."""

    def __init__(
        self,
        memory: Optional[BitMemory] = None,
        tracker: Optional[BitSatisfactionTracker] = None,
        governor: Optional[BitGovernor] = None,
        entropy_monitor: Optional[EntropyMonitor] = None,
        seed: int = 42,
        schema_id: Optional[str] = None
    ):
        self.memory = memory or BitMemory()
        self.tracker = tracker or BitSatisfactionTracker()
        self.governor = governor or BitGovernor(phi_threshold=0.6, lcg_seed=seed)
        self.entropy_monitor = entropy_monitor or EntropyMonitor(stagnation_threshold=0.35, stagnation_cycles=15)
        self.seed = seed
        self.ctx_lcg = DeterministicLCG(seed)
        self.revival_lcg = DeterministicLCG(seed + 1)
        self.rules: List[BitRule] = []
        self.active_schema_id: Optional[str] = schema_id
        self.cycle_counter: int = 0

    @classmethod
    def from_schema(
        cls,
        schema_source: Union[str, Dict[str, Any]],
        seed: int = 42,
        phi_threshold: float = 0.6,
        stagnation_threshold: float = 0.35,
        stagnation_cycles: int = 15,
        auto_rules: bool = True
    ) -> 'BitWeaveDRM':
        """Instantiates a configured BitWeaveDRM system directly from a schema file, JSON string, or dict."""
        memory = BitMemory()
        
        if isinstance(schema_source, str) and os.path.exists(schema_source):
            with open(schema_source, "r", encoding="utf-8") as f:
                schema_content = f.read()
            schema_id = memory.register_schema(schema_content)
        else:
            schema_id = memory.register_schema(schema_source)

        governor = BitGovernor(phi_threshold=phi_threshold, lcg_seed=seed)
        entropy_monitor = EntropyMonitor(
            stagnation_threshold=stagnation_threshold,
            stagnation_cycles=stagnation_cycles
        )

        drm = cls(
            memory=memory,
            governor=governor,
            entropy_monitor=entropy_monitor,
            seed=seed,
            schema_id=schema_id
        )

        if auto_rules:
            generated_rules = memory.create_rules_from_bindings(schema_id)
            for rule in generated_rules:
                drm.add_rule(rule)

        return drm

    @property
    def width(self) -> int:
        """Returns the bit-width of the active schema (default 32 if none registered)."""
        if self.active_schema_id:
            return self.memory.get_schema(self.active_schema_id).width
        return 32

    def add_rule(self, rule: BitRule) -> None:
        """Adds a BitRule to the active simulation rule set and tracker."""
        self.rules.append(rule)
        self.tracker.register_rule(rule)

    def step(self, context: Optional[Union[BitWord, int]] = None) -> Dict[str, Any]:
        """Executes a single simulation cycle.
        
        Args:
            context: Optional BitWord or int. If None, a deterministic pseudo-random 
                     BitWord matching the schema width is generated.
        
        Returns:
            Dict with cycle metrics, evaluation results, and adaptive interventions.
        """
        self.cycle_counter += 1

        # 1. Resolve context BitWord
        if context is None:
            raw_val = self.ctx_lcg.next_int()
            if self.width == 64:
                raw_val = (raw_val << 32) | self.ctx_lcg.next_int()
            ctx = BitWord(raw_val, width_bits=self.width)
        elif isinstance(context, int):
            ctx = BitWord(context, width_bits=self.width)
        elif isinstance(context, BitWord):
            ctx = context
        else:
            raise TypeError(f"Context must be BitWord, int, or None, got {type(context).__name__}")

        # 2. Evaluate all rules and record observations
        satisfied_map = {}
        for rule in self.rules:
            is_satisfied = self.memory.evaluate_bound(ctx, rule)
            satisfied_map[rule.rid] = is_satisfied
            for f_idx in range(len(rule.fields)):
                self.tracker.observe(rule.rid, f_idx, is_satisfied)

        # 3. Apply governor Φ balance
        perturbed = self.governor.balance(self.rules, self.tracker, cycle=self.cycle_counter)

        # 4. Monitor entropy H stagnation and apply emergency revival if triggered
        stagnant = self.entropy_monitor.observe_cycle(self.tracker)
        revived = []
        if stagnant:
            revived = self.entropy_monitor.emergency_revive(self.rules, self.revival_lcg)

        # 5. Compute cycle metrics
        phi = self.governor.compute_phi(self.rules)
        rates = self.tracker.get_all_rates()
        entropy = self.entropy_monitor.compute_entropy(rates)

        return {
            "cycle": self.cycle_counter,
            "context": ctx,
            "phi": phi,
            "entropy": entropy,
            "satisfied": satisfied_map,
            "perturbed": perturbed,
            "revived": revived,
            "rates": rates
        }

    def run(self, cycles: int) -> List[Dict[str, Any]]:
        """Runs the simulation for a specified number of cycles, returning all step results."""
        return [self.step() for _ in range(cycles)]

    def get_metrics(self) -> Dict[str, Any]:
        """Returns comprehensive real-time status and health metrics."""
        rates = self.tracker.get_all_rates()
        return {
            "cycles_completed": self.cycle_counter,
            "phi": self.governor.compute_phi(self.rules),
            "entropy": self.entropy_monitor.compute_entropy(rates),
            "low_entropy_streak": self.entropy_monitor.get_streak(),
            "total_perturbations": len(self.governor.get_perturbation_log()),
            "rule_confidence_rates": rates,
            "active_rules_count": sum(1 for r in self.rules if r.is_active())
        }

    def save_state(self, path: str) -> None:
        """Saves complete runtime state to a snapshot file."""
        StateManager.save(
            path,
            memory=self.memory,
            rules=self.rules,
            tracker=self.tracker,
            governor=self.governor,
            entropy_monitor=self.entropy_monitor,
            cycle=self.cycle_counter
        )

    @classmethod
    def load_state(cls, path: str, seed: int = 42) -> 'BitWeaveDRM':
        """Restores a BitWeaveDRM instance from a saved snapshot file."""
        snapshot = StateManager.load(path)
        memory, rules, tracker, governor, entropy_monitor, cycle = StateManager.restore(snapshot)

        # Infer active schema if available
        schemas = memory.list_schemas()
        active_schema_id = schemas[0] if schemas else None

        drm = cls(
            memory=memory,
            tracker=tracker,
            governor=governor,
            entropy_monitor=entropy_monitor,
            seed=seed,
            schema_id=active_schema_id
        )
        drm.rules = rules
        drm.cycle_counter = cycle
        return drm
