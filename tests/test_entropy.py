import pytest
from bitweave_drm import BitRule, BitSatisfactionTracker, EntropyMonitor, DeterministicLCG


def test_entropy_calculation():
    em = EntropyMonitor()
    
    # Perfectly random rates (0.5) -> High entropy
    h_max = em.compute_entropy({"r1": 0.5, "r2": 0.5})
    assert h_max > 0.95

    # Low entropy rates (0.01 / 0.99) -> Low entropy
    h_min = em.compute_entropy({"r1": 0.99, "r2": 0.01})
    assert h_min < 0.2


def test_entropy_stagnation_revival():
    em = EntropyMonitor(stagnation_threshold=0.35, stagnation_cycles=3)
    tracker = BitSatisfactionTracker()
    r = BitRule(rid="r1", fields=[(0xFF, 0x01)])
    tracker.register_rule(r)

    # Force low entropy by recording 100% successes
    for _ in range(10):
        r.record(0, True)

    assert em.observe_cycle(tracker) is False  # cycle 1
    assert em.observe_cycle(tracker) is False  # cycle 2
    assert em.observe_cycle(tracker) is True   # cycle 3 stagnation!

    lcg = DeterministicLCG(42)
    revived = em.emergency_revive([r], lcg)
    assert len(revived) == 1
    assert em.get_streak() == 0
