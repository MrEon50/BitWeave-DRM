"""Deterministic system state snapshot serialization and persistence manager."""

import json
import os
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import List, Dict, Any, Tuple

from bitweave_drm.core.rules import BitRule
from bitweave_drm.memory.memory import BitMemory
from bitweave_drm.adaptive.tracker import BitSatisfactionTracker
from bitweave_drm.adaptive.governor import BitGovernor
from bitweave_drm.adaptive.entropy import EntropyMonitor


@dataclass
class SystemSnapshot:
    version: str
    created_at: str
    cycle_counter: int
    memory: Dict[str, Any]
    rules: List[Dict[str, Any]]
    tracker: Dict[str, Any]
    governor: Dict[str, Any]
    entropy_monitor: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "version": self.version,
            "created_at": self.created_at,
            "cycle_counter": self.cycle_counter,
            "memory": self.memory,
            "rules": self.rules,
            "tracker": self.tracker,
            "governor": self.governor,
            "entropy_monitor": self.entropy_monitor
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> 'SystemSnapshot':
        return cls(
            version=d.get("version", "1.0.0"),
            created_at=d.get("created_at", ""),
            cycle_counter=d.get("cycle_counter", 0),
            memory=d["memory"],
            rules=d["rules"],
            tracker=d["tracker"],
            governor=d["governor"],
            entropy_monitor=d["entropy_monitor"]
        )


class StateManager:
    VERSION = "1.0.0"

    @classmethod
    def save(cls, path: str, *, memory: BitMemory, rules: List[BitRule],
             tracker: BitSatisfactionTracker, governor: BitGovernor,
             entropy_monitor: EntropyMonitor, cycle: int = 0) -> None:
        """Serializes complete module state into a JSON snapshot. Uses atomic write."""
        snapshot = SystemSnapshot(
            version=cls.VERSION,
            created_at=datetime.now(timezone.utc).isoformat(),
            cycle_counter=cycle,
            memory=memory.to_dict(),
            rules=[r.to_dict() for r in rules],
            tracker=tracker.to_dict(),
            governor=governor.to_dict(),
            entropy_monitor=entropy_monitor.to_dict()
        )

        dir_name = os.path.dirname(os.path.abspath(path))
        os.makedirs(dir_name, exist_ok=True)

        # Atomic write pattern: write to temp file first, then replace
        with tempfile.NamedTemporaryFile('w', dir=dir_name, delete=False, encoding='utf-8') as tf:
            json.dump(snapshot.to_dict(), tf, indent=2)
            temp_path = tf.name

        os.replace(temp_path, path)

    @classmethod
    def load(cls, path: str) -> SystemSnapshot:
        """Loads and parses JSON snapshot file."""
        if not os.path.exists(path):
            raise FileNotFoundError(f"Snapshot file not found: {path}")
        with open(path, 'r', encoding='utf-8') as f:
            d = json.load(f)
        return SystemSnapshot.from_dict(d)

    @classmethod
    def restore(cls, snapshot: SystemSnapshot) -> Tuple[BitMemory, List[BitRule], BitSatisfactionTracker, BitGovernor, EntropyMonitor, int]:
        """Restores live runtime objects from a SystemSnapshot."""
        memory = BitMemory.from_dict(snapshot.memory)
        rules = [BitRule.from_dict(rd) for rd in snapshot.rules]
        tracker = BitSatisfactionTracker.from_dict(snapshot.tracker)
        governor = BitGovernor.from_dict(snapshot.governor)
        entropy_monitor = EntropyMonitor.from_dict(snapshot.entropy_monitor)
        cycle = snapshot.cycle_counter

        return memory, rules, tracker, governor, entropy_monitor, cycle
