"""Unit tests for BitRule relational operators, max_safe evaluation, and statistics decay/reset."""

import pytest
from bitweave_drm.core.bitword import BitWord
from bitweave_drm.core.engine import evaluate_rule
from bitweave_drm.core.rules import (
    BitRule,
    OP_EQ,
    OP_LTE,
    OP_GTE,
    OP_NE,
    OP_ALL,
    OP_ANY
)
from bitweave_drm.memory.memory import BitMemory


def test_operator_constants():
    assert OP_EQ == "eq"
    assert OP_LTE == "lte"
    assert OP_GTE == "gte"
    assert OP_NE == "ne"
    assert OP_ALL == "all"
    assert OP_ANY == "any"


def test_evaluate_rule_operators():
    # Field mask covers lowest 8 bits: 0xFF
    mask = 0xFF
    
    # 1. OP_EQ (and default 2-tuple)
    r_eq = BitRule(rid="eq_test", fields=[(mask, 10, OP_EQ)])
    r_eq_default = BitRule(rid="eq_def_test", fields=[(mask, 10)])
    assert evaluate_rule(BitWord(10, 32), r_eq) is True
    assert evaluate_rule(BitWord(10, 32), r_eq_default) is True
    assert evaluate_rule(BitWord(11, 32), r_eq) is False

    # 2. OP_LTE
    r_lte = BitRule(rid="lte_test", fields=[(mask, 50, OP_LTE)])
    assert evaluate_rule(BitWord(30, 32), r_lte) is True
    assert evaluate_rule(BitWord(50, 32), r_lte) is True
    assert evaluate_rule(BitWord(51, 32), r_lte) is False

    # 3. OP_GTE
    r_gte = BitRule(rid="gte_test", fields=[(mask, 50, OP_GTE)])
    assert evaluate_rule(BitWord(60, 32), r_gte) is True
    assert evaluate_rule(BitWord(50, 32), r_gte) is True
    assert evaluate_rule(BitWord(49, 32), r_gte) is False

    # 4. OP_NE
    r_ne = BitRule(rid="ne_test", fields=[(mask, 0, OP_NE)])
    assert evaluate_rule(BitWord(1, 32), r_ne) is True
    assert evaluate_rule(BitWord(0, 32), r_ne) is False

    # 5. OP_ALL
    r_all = BitRule(rid="all_test", fields=[(0x0F, 0x0F, OP_ALL)])
    assert evaluate_rule(BitWord(0x0F, 32), r_all) is True
    assert evaluate_rule(BitWord(0x1F, 32), r_all) is True
    assert evaluate_rule(BitWord(0x07, 32), r_all) is False

    # 6. OP_ANY
    r_any = BitRule(rid="any_test", fields=[(0xF0, 0, OP_ANY)])
    assert evaluate_rule(BitWord(0x10, 32), r_any) is True
    assert evaluate_rule(BitWord(0x0F, 32), r_any) is False


def test_max_safe_schema_evaluation():
    """Verify that schema with max_safe correctly creates an LTE rule."""
    schema_json = {
        "schema_id": "test_max_safe_schema",
        "width": 32,
        "fields": [
            {"name": "counter", "offset": 0, "width": 16, "min_val": 0, "max_val": 65535}
        ],
        "rule_bindings": [
            {"rule_id": "protect_counter", "matches_field": "counter", "max_safe": 8000}
        ]
    }
    mem = BitMemory()
    mem.register_schema(schema_json)
    rules = mem.create_rules_from_bindings("test_max_safe_schema")
    
    assert len(rules) == 1
    r = rules[0]
    assert r.rid == "protect_counter"
    assert r.polarity == -1

    # Counter = 5000 <= 8000 -> True
    assert mem.evaluate_bound(BitWord(5000, 32), r) is True
    # Counter = 8000 <= 8000 -> True
    assert mem.evaluate_bound(BitWord(8000, 32), r) is True
    # Counter = 8001 <= 8000 -> False
    assert mem.evaluate_bound(BitWord(8001, 32), r) is False


def test_rule_reset_statistics():
    r = BitRule(rid="r_reset", fields=[(0xFF, 0x01)])
    for _ in range(5):
        r.record(0, True)
    for _ in range(5):
        r.record(0, False)

    assert r.field_trials[0] == 10
    assert r.field_hits[0] == 5
    assert len(r.satisfaction_window) == 10

    r.reset_statistics()
    assert r.field_trials[0] == 0
    assert r.field_hits[0] == 0
    assert len(r.satisfaction_window) == 0
    assert r.confidence(0) == 0.5  # default on 0 trials


def test_rule_decay_statistics():
    r = BitRule(rid="r_decay", fields=[(0xFF, 0x01)])
    for _ in range(8):
        r.record(0, True)
    for _ in range(2):
        r.record(0, False)

    assert r.field_trials[0] == 10
    assert r.field_hits[0] == 8

    r.decay_statistics(factor=0.5)
    assert r.field_trials[0] == 5
    assert r.field_hits[0] == 4


def test_windowed_confidence():
    r = BitRule(rid="r_win", fields=[(0xFF, 0x01)])
    assert r.windowed_confidence() == 0.5

    r.record(0, True)
    r.record(0, True)
    r.record(0, False)

    assert abs(r.windowed_confidence() - 2/3) < 0.001
    assert abs(r.windowed_confidence(field_idx=0) - 2/3) < 0.001
