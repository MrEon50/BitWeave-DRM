"""Unit tests for BitWeaveDRM high-level facade."""

import os
import tempfile
import pytest
from bitweave_drm import BitWeaveDRM, BitWord, BitRule


def test_facade_from_schema_and_step():
    schema_dict = {
        "schema_id": "facade_test_v1",
        "width": 32,
        "fields": [
            {"name": "status", "offset": 0, "width": 8, "min_val": 0, "max_val": 255},
            {"name": "counter", "offset": 8, "width": 24, "min_val": 0}
        ],
        "rule_bindings": [
            {"rule_id": "status_active", "matches_field": "status", "expected_value": 1},
            {"rule_id": "counter_safe", "matches_field": "counter", "max_safe": 1000}
        ]
    }

    drm = BitWeaveDRM.from_schema(schema_dict, seed=123)
    assert drm.width == 32
    assert len(drm.rules) == 2

    # Step with automatic context generation
    step1 = drm.step()
    assert step1["cycle"] == 1
    assert isinstance(step1["context"], BitWord)
    assert "status_active" in step1["satisfied"]
    assert "counter_safe" in step1["satisfied"]

    # Step with explicit context int (status=1, counter=500 -> 500<<8 | 1)
    explicit_ctx = (500 << 8) | 1
    step2 = drm.step(explicit_ctx)
    assert step2["cycle"] == 2
    assert step2["satisfied"]["status_active"] is True
    assert step2["satisfied"]["counter_safe"] is True

    # Multi-step run
    results = drm.run(10)
    assert len(results) == 10
    assert drm.cycle_counter == 12

    # Verify metrics
    metrics = drm.get_metrics()
    assert metrics["cycles_completed"] == 12
    assert "status_active" in metrics["rule_confidence_rates"]


def test_facade_persistence_save_load():
    schema_dict = {
        "schema_id": "facade_persist_v1",
        "width": 32,
        "fields": [
            {"name": "phase", "offset": 0, "width": 8, "values": {"0": "idle", "1": "run"}},
            {"name": "score", "offset": 8, "width": 24, "min_val": 0}
        ],
        "rule_bindings": [
            {"rule_id": "phase_run", "matches_field": "phase", "expected_value": 1}
        ]
    }

    drm = BitWeaveDRM.from_schema(schema_dict, seed=42)
    drm.run(5)
    assert drm.cycle_counter == 5

    with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False) as tf:
        temp_path = tf.name

    try:
        drm.save_state(temp_path)
        assert os.path.exists(temp_path)

        # Restore from snapshot
        restored_drm = BitWeaveDRM.load_state(temp_path, seed=42)
        assert restored_drm.cycle_counter == 5
        assert len(restored_drm.rules) == 1
        assert restored_drm.rules[0].rid == "phase_run"

        # Resume simulation from loaded state
        step_res = restored_drm.step()
        assert step_res["cycle"] == 6
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)
