import pytest
from bitweave_drm import (
    BitWord,
    BitMemory,
    BitSatisfactionTracker,
    BitGovernor,
    EntropyMonitor,
    DeterministicLCG
)


def test_end_to_end_deterministic_simulation():
    def run_sim(seed: int):
        schema_json = {
            "schema_id": "sim_v1",
            "width": 32,
            "fields": [
                {"name": "status", "offset": 0, "width": 8},
                {"name": "val",    "offset": 8, "width": 24}
            ],
            "rule_bindings": [
                {"rule_id": "rule_status", "matches_field": "status", "expected_value": 0x42}
            ]
        }
        memory = BitMemory()
        memory.register_schema(schema_json)
        rules = memory.create_rules_from_bindings("sim_v1")

        tracker = BitSatisfactionTracker()
        for r in rules:
            tracker.register_rule(r)

        governor = BitGovernor(phi_threshold=0.5, lcg_seed=seed)
        entropy_mon = EntropyMonitor(stagnation_threshold=0.35, stagnation_cycles=10)
        lcg = DeterministicLCG(seed)

        log = []
        for c in range(1, 51):
            ctx = BitWord(lcg.next_int(), 32)
            for r in rules:
                satisfied = memory.evaluate_bound(ctx, r)
                tracker.observe(r.rid, 0, satisfied)
            
            governor.balance(rules, tracker, cycle=c)
            if entropy_mon.observe_cycle(tracker):
                entropy_mon.emergency_revive(rules, lcg)
            
            log.append((c, int(ctx), governor.compute_phi(rules)))
        
        return log

    log1 = run_sim(seed=42)
    log2 = run_sim(seed=42)

    # Determinism assertion: Same seed MUST yield identical simulation logs
    assert log1 == log2
