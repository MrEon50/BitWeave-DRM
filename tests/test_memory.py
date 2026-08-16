import pytest
from bitweave_drm import BitWord, BitMemory


def test_bit_memory_operations():
    schema_json = {
        "schema_id": "sys_v1",
        "width": 32,
        "fields": [
            {"name": "mode", "offset": 0, "width": 8, "values": {"0": "idle", "1": "active"}},
            {"name": "cnt",  "offset": 8, "width": 16}
        ],
        "rule_bindings": [
            {"rule_id": "active_rule", "matches_field": "mode", "expected_value": 1}
        ]
    }

    mem = BitMemory()
    mem.register_schema(schema_json)

    # Read field
    w = BitWord(0x00123401, 32)
    assert mem.read_field("sys_v1", "mode", w) == 1
    assert mem.read_field("sys_v1", "cnt", w) == 0x1234

    # Write field
    w_updated = mem.write_field("sys_v1", "mode", w, 0)
    assert mem.read_field("sys_v1", "mode", w_updated) == 0
    assert mem.read_field("sys_v1", "cnt", w_updated) == 0x1234

    # Rule generation
    rules = mem.create_rules_from_bindings("sys_v1")
    assert len(rules) == 1
    assert rules[0].rid == "active_rule"


def test_read_all_fields():
    mem = BitMemory()
    mem.register_schema({
        "schema_id": "multi",
        "width": 16,
        "fields": [
            {"name": "lo", "offset": 0, "width": 8},
            {"name": "hi", "offset": 8, "width": 8}
        ]
    })
    w = BitWord(0xABCD, 16)
    all_fields = mem.read_all_fields("multi", w)
    assert all_fields["lo"] == 0xCD
    assert all_fields["hi"] == 0xAB


def test_write_field_validates_range():
    """Writing a value outside field constraints should raise ValueError."""
    mem = BitMemory()
    mem.register_schema({
        "schema_id": "ranged",
        "width": 32,
        "fields": [{"name": "prio", "offset": 0, "width": 4, "min_val": 1, "max_val": 10}]
    })
    w = BitWord(0, 32)

    # Value 0 is below min_val=1
    with pytest.raises(ValueError):
        mem.write_field("ranged", "prio", w, 0)

    # Value 11 is above max_val=10
    with pytest.raises(ValueError):
        mem.write_field("ranged", "prio", w, 11)

    # Value 5 is within range
    w2 = mem.write_field("ranged", "prio", w, 5)
    assert mem.read_field("ranged", "prio", w2) == 5


def test_unknown_schema_raises():
    mem = BitMemory()
    with pytest.raises(KeyError):
        mem.get_schema("nonexistent")


def test_unknown_field_raises():
    mem = BitMemory()
    mem.register_schema({
        "schema_id": "test", "width": 32,
        "fields": [{"name": "f1", "offset": 0, "width": 8}]
    })
    w = BitWord(0, 32)
    with pytest.raises(KeyError):
        mem.read_field("test", "nonexistent", w)


def test_memory_serialization_roundtrip():
    mem = BitMemory()
    mem.register_schema({
        "schema_id": "rt", "width": 16,
        "fields": [{"name": "a", "offset": 0, "width": 8}]
    })
    d = mem.to_dict()
    mem2 = BitMemory.from_dict(d)
    assert "rt" in mem2.list_schemas()
    w = BitWord(0x42, 16)
    assert mem2.read_field("rt", "a", w) == 0x42
