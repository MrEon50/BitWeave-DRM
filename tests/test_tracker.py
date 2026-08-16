import pytest
from bitweave_drm import BitRule, BitSatisfactionTracker


def test_satisfaction_tracker():
    r1 = BitRule(rid="r1", fields=[(0xFF, 0x01)])
    tracker = BitSatisfactionTracker()
    tracker.register_rule(r1)

    tracker.observe("r1", 0, True)
    tracker.observe("r1", 0, True)
    tracker.observe("r1", 0, False)

    assert tracker.get_field_confidence("r1", 0) == 2 / 3
    assert tracker.get_confidence("r1") == 2 / 3
    rates = tracker.get_all_rates()
    assert rates["r1"] == 2 / 3


def test_zero_trial_confidence():
    """Zero-trial rules should return 0.5 default confidence."""
    r = BitRule(rid="fresh", fields=[(0xFF, 0x42)])
    tracker = BitSatisfactionTracker()
    tracker.register_rule(r)

    assert tracker.get_confidence("fresh") == 0.5
    assert tracker.get_field_confidence("fresh", 0) == 0.5


def test_unregistered_rule_observe_raises():
    """Observing an unregistered rule should raise KeyError."""
    tracker = BitSatisfactionTracker()
    with pytest.raises(KeyError):
        tracker.observe("ghost", 0, True)


def test_multi_field_tracking():
    """Track hits/trials independently across multiple fields in one rule."""
    r = BitRule(rid="multi", fields=[(0xFF, 0x01), (0xFF00, 0x0200)])
    tracker = BitSatisfactionTracker()
    tracker.register_rule(r)

    # Field 0: 2/3 success
    tracker.observe("multi", 0, True)
    tracker.observe("multi", 0, True)
    tracker.observe("multi", 0, False)

    # Field 1: 1/2 success
    tracker.observe("multi", 1, True)
    tracker.observe("multi", 1, False)

    assert abs(tracker.get_field_confidence("multi", 0) - 2/3) < 0.001
    assert tracker.get_field_confidence("multi", 1) == 0.5

    # Lowest confidence field should be field 1
    assert tracker.get_lowest_confidence_field("multi") == 1


def test_unregistered_rule_confidence_default():
    """Querying confidence for unregistered rule should return 0.5."""
    tracker = BitSatisfactionTracker()
    assert tracker.get_confidence("nonexistent") == 0.5
    assert tracker.get_field_confidence("nonexistent", 0) == 0.5
