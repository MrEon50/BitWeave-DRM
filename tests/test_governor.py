import pytest
from bitweave_drm import BitRule, BitGovernor, BitSatisfactionTracker


def test_governor_phi_computation():
    r_exp1 = BitRule(rid="e1", fields=[(0xFF, 0x01)], polarity=1)
    r_exp2 = BitRule(rid="e2", fields=[(0xFF, 0x02)], polarity=1)
    r_prot = BitRule(rid="p1", fields=[(0xFF, 0x03)], polarity=-1)

    r_exp1.record(0, True)
    r_exp2.record(0, True)
    r_prot.record(0, True)

    gov = BitGovernor(phi_threshold=0.5)
    rules = [r_exp1, r_exp2, r_prot]

    # 2 expand vs 1 protect -> phi = (2-1)/3 = 0.333
    phi = gov.compute_phi(rules)
    assert abs(phi - 0.3333) < 0.01


def test_governor_perturbation_trigger():
    r_exp1 = BitRule(rid="e1", fields=[(0xFF, 0x01)], polarity=1)
    r_exp2 = BitRule(rid="e2", fields=[(0xFF, 0x02)], polarity=1)

    r_exp1.record(0, True)
    r_exp2.record(0, True)

    tracker = BitSatisfactionTracker()
    tracker.register_rule(r_exp1)
    tracker.register_rule(r_exp2)

    gov = BitGovernor(phi_threshold=0.5, lcg_seed=42)
    rules = [r_exp1, r_exp2]

    # phi = 1.0 > 0.5 -> triggers perturbation
    perturbed = gov.balance(rules, tracker, cycle=1)
    assert len(perturbed) == 1
    assert len(gov.get_perturbation_log()) == 1


def test_governor_all_protect():
    """When all rules are protect polarity, phi = -1.0."""
    rules = [
        BitRule(rid="p1", fields=[(0xFF, 0x01)], polarity=-1),
        BitRule(rid="p2", fields=[(0xFF, 0x02)], polarity=-1),
    ]
    for r in rules:
        r.record(0, True)

    gov = BitGovernor(phi_threshold=0.5)
    phi = gov.compute_phi(rules)
    assert phi == -1.0


def test_governor_no_active_rules():
    """No active rules (zero trials) should return phi = 0.0."""
    rules = [
        BitRule(rid="r1", fields=[(0xFF, 0x01)], polarity=1),
        BitRule(rid="r2", fields=[(0xFF, 0x02)], polarity=-1),
    ]
    gov = BitGovernor(phi_threshold=0.5)
    phi = gov.compute_phi(rules)
    assert phi == 0.0


def test_governor_balanced_no_perturbation():
    """Balanced rules (phi = 0.0) should not trigger perturbation."""
    r_exp = BitRule(rid="e1", fields=[(0xFF, 0x01)], polarity=1)
    r_prot = BitRule(rid="p1", fields=[(0xFF, 0x02)], polarity=-1)
    r_exp.record(0, True)
    r_prot.record(0, True)

    tracker = BitSatisfactionTracker()
    tracker.register_rule(r_exp)
    tracker.register_rule(r_prot)

    gov = BitGovernor(phi_threshold=0.5)
    perturbed = gov.balance([r_exp, r_prot], tracker, cycle=1)
    assert perturbed == []


def test_governor_serialization_roundtrip():
    gov = BitGovernor(phi_threshold=0.7, lcg_seed=123)
    rules = [BitRule(rid="r1", fields=[(0xFF, 0x01)], polarity=1)]
    rules[0].record(0, True)
    tracker = BitSatisfactionTracker()
    tracker.register_rule(rules[0])
    gov.balance(rules, tracker, cycle=1)

    d = gov.to_dict()
    gov2 = BitGovernor.from_dict(d)
    assert gov2._phi_threshold == 0.7
    assert gov2._lcg.get_state() == gov._lcg.get_state()
    assert len(gov2.get_history()) == len(gov.get_history())
