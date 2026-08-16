import pytest
from bitweave_drm.memory.schema import parse_schema, SchemaValidationError


def test_valid_schema_parsing():
    valid_json = """
    {
      "schema_id": "test_schema",
      "width": 32,
      "fields": [
        {"name": "f1", "offset": 0, "width": 8},
        {"name": "f2", "offset": 8, "width": 8}
      ],
      "rule_bindings": [
        {"rule_id": "r1", "matches_field": "f1", "expected_value": 10}
      ]
    }
    """
    schema = parse_schema(valid_json)
    assert schema.schema_id == "test_schema"
    assert schema.width == 32
    assert "f1" in schema.fields
    assert "f2" in schema.fields


def test_overlapping_fields_detection():
    overlapping_json = """
    {
      "schema_id": "overlap_schema",
      "width": 32,
      "fields": [
        {"name": "f1", "offset": 0, "width": 8},
        {"name": "f2", "offset": 4, "width": 8}
      ]
    }
    """
    with pytest.raises(SchemaValidationError) as excinfo:
        parse_schema(overlapping_json)
    assert "overlaps" in str(excinfo.value)


def test_invalid_json_string():
    """Schema parser should raise SchemaValidationError on malformed JSON."""
    with pytest.raises(SchemaValidationError, match="Invalid JSON"):
        parse_schema("{not valid json}")


def test_missing_schema_id():
    """Missing schema_id should raise SchemaValidationError."""
    with pytest.raises(SchemaValidationError, match="schema_id"):
        parse_schema({"width": 32, "fields": []})


def test_invalid_width():
    """Non-standard width should raise SchemaValidationError."""
    with pytest.raises(SchemaValidationError, match="Width"):
        parse_schema({"schema_id": "bad", "width": 24, "fields": []})


def test_field_exceeds_width():
    """Field whose offset+width exceeds schema width should fail."""
    with pytest.raises(SchemaValidationError, match="exceeds"):
        parse_schema({
            "schema_id": "exceed",
            "width": 8,
            "fields": [{"name": "big", "offset": 4, "width": 8}]
        })


def test_values_key_out_of_capacity():
    """BUG-4: Values keys exceeding field capacity should be rejected."""
    with pytest.raises(SchemaValidationError, match="outside capacity"):
        parse_schema({
            "schema_id": "bad_vals",
            "width": 32,
            "fields": [{"name": "tiny", "offset": 0, "width": 2, "values": {"99": "impossible"}}]
        })


def test_rule_binding_references_unknown_field():
    """Rule binding referencing a non-existent field should fail."""
    with pytest.raises(SchemaValidationError, match="unknown field"):
        parse_schema({
            "schema_id": "bad_bind",
            "width": 32,
            "fields": [{"name": "f1", "offset": 0, "width": 8}],
            "rule_bindings": [{"rule_id": "r1", "matches_field": "nonexistent", "expected_value": 1}]
        })


def test_duplicate_field_names():
    """Duplicate field names should raise SchemaValidationError."""
    with pytest.raises(SchemaValidationError, match="Duplicate"):
        parse_schema({
            "schema_id": "dups",
            "width": 32,
            "fields": [
                {"name": "f1", "offset": 0, "width": 8},
                {"name": "f1", "offset": 8, "width": 8}
            ]
        })


def test_rule_binding_expected_value_out_of_capacity():
    """Rule binding expected_value exceeding field capacity should fail validation."""
    with pytest.raises(SchemaValidationError, match="outside capacity"):
        parse_schema({
            "schema_id": "bad_exp_val",
            "width": 32,
            "fields": [{"name": "f1", "offset": 0, "width": 4}],  # max 15
            "rule_bindings": [{"rule_id": "r1", "matches_field": "f1", "expected_value": 20}]
        })


def test_rule_binding_max_safe_out_of_capacity():
    """Rule binding max_safe exceeding field capacity should fail validation."""
    with pytest.raises(SchemaValidationError, match="outside capacity"):
        parse_schema({
            "schema_id": "bad_max_safe",
            "width": 32,
            "fields": [{"name": "f1", "offset": 0, "width": 4}],  # max 15
            "rule_bindings": [{"rule_id": "r1", "matches_field": "f1", "max_safe": 99}]
        })

