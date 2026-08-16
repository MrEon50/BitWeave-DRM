import pytest
from bitweave_drm.core.rules import BitRule


def test_bitrule_default_isolation():
    r1 = BitRule(rid="r1", fields=[(0xFF, 0x01)])
    r2 = BitRule(rid="r2", fields=[(0xFF, 0x02)])

    r1.record(0, True)
    assert r1.field_hits[0] == 1
    assert r2.field_hits[0] == 0  # Ensures default_factory works correctly


def test_bitrule_confidence_calculation():
    r = BitRule(rid="r1", fields=[(0xFF, 0x01)])
    assert r.confidence(0) == 0.5  # default when 0 trials

    r.record(0, True)
    r.record(0, False)
    assert r.confidence(0) == 0.5

    r.record(0, True)
    assert r.confidence(0) == 2 / 3


def test_bitrule_serialization():
    r = BitRule(rid="r1", fields=[(0xFF, 0x01)], polarity=1)
    r.record(0, True)
    
    d = r.to_dict()
    r_restored = BitRule.from_dict(d)
    
    assert r_restored.rid == r.rid
    assert r_restored.polarity == r.polarity
    assert r_restored.field_hits[0] == 1
