import os
import tempfile
import json
import pytest
from bitweave_drm import (
    BitMemory,
    BitRule,
    BitSatisfactionTracker,
    BitGovernor,
    EntropyMonitor,
    StateManager
)


def test_persistence_save_load_restore(tmp_path=None):
    if tmp_path is None:
        temp_dir = tempfile.TemporaryDirectory()
        dir_path = temp_dir.name
    else:
        temp_dir = None
        dir_path = str(tmp_path)

    save_file = os.path.join(dir_path, "snapshot.json")

    memory = BitMemory()
    schema_json = {
        "schema_id": "p_sys",
        "width": 32,
        "fields": [{"name": "f1", "offset": 0, "width": 8}]
    }
    memory.register_schema(schema_json)

    r1 = BitRule(rid="r1", fields=[(0xFF, 0x01)], polarity=1)
    r1.record(0, True)

    tracker = BitSatisfactionTracker()
    tracker.register_rule(r1)

    governor = BitGovernor(phi_threshold=0.5, lcg_seed=42)
    entropy_mon = EntropyMonitor()

    # Save
    StateManager.save(
        save_file,
        memory=memory,
        rules=[r1],
        tracker=tracker,
        governor=governor,
        entropy_monitor=entropy_mon,
        cycle=50
    )

    assert os.path.exists(save_file)

    # Load & Restore
    snapshot = StateManager.load(save_file)
    mem_res, rules_res, track_res, gov_res, ent_res, cycle_res = StateManager.restore(snapshot)

    assert cycle_res == 50
    assert "p_sys" in mem_res.list_schemas()
    assert len(rules_res) == 1
    assert rules_res[0].rid == "r1"
    assert track_res.get_confidence("r1") == 1.0

    if temp_dir is not None:
        temp_dir.cleanup()


def test_persistence_version_field(tmp_path=None):
    """Snapshot JSON must contain version field."""
    if tmp_path is None:
        temp_dir = tempfile.TemporaryDirectory()
        dir_path = temp_dir.name
    else:
        temp_dir = None
        dir_path = str(tmp_path)

    save_file = os.path.join(dir_path, "ver_test.json")

    memory = BitMemory()
    memory.register_schema({"schema_id": "v", "width": 32, "fields": []})
    tracker = BitSatisfactionTracker()
    governor = BitGovernor()
    entropy_mon = EntropyMonitor()

    StateManager.save(
        save_file,
        memory=memory, rules=[], tracker=tracker,
        governor=governor, entropy_monitor=entropy_mon, cycle=0
    )

    with open(save_file, 'r') as f:
        data = json.load(f)

    assert "version" in data
    assert data["version"] == "1.0.0"
    assert "created_at" in data
    assert "cycle_counter" in data

    if temp_dir is not None:
        temp_dir.cleanup()


def test_persistence_file_not_found():
    """Loading a non-existent file should raise FileNotFoundError."""
    with pytest.raises(FileNotFoundError):
        StateManager.load("nonexistent_path_12345.json")


def test_persistence_atomic_write(tmp_path=None):
    """Save should produce a valid JSON file (atomic write pattern)."""
    if tmp_path is None:
        temp_dir = tempfile.TemporaryDirectory()
        dir_path = temp_dir.name
    else:
        temp_dir = None
        dir_path = str(tmp_path)

    save_file = os.path.join(dir_path, "atomic.json")

    memory = BitMemory()
    memory.register_schema({"schema_id": "a", "width": 32, "fields": []})

    StateManager.save(
        save_file,
        memory=memory, rules=[], tracker=BitSatisfactionTracker(),
        governor=BitGovernor(), entropy_monitor=EntropyMonitor(), cycle=99
    )

    # File must be valid JSON and parse without error
    with open(save_file, 'r') as f:
        data = json.load(f)
    assert data["cycle_counter"] == 99

    if temp_dir is not None:
        temp_dir.cleanup()
