import pytest
from bitweave_drm.core.fields import BitFieldGroup


def test_bitfield_group_creation():
    fg = BitFieldGroup(name="phase", offset=4, width=4, min_val=0, max_val=15)
    assert fg.mask == 0xF0
    assert fg.capacity() == 15
    assert fg.validate_value(10) is True
    assert fg.validate_value(20) is False


def test_bitfield_group_immutable():
    fg = BitFieldGroup(name="phase", offset=0, width=8, values={0: "idle"})
    with pytest.raises(Exception):
        fg.values[1] = "run"


def test_bitfield_group_min_max_fallback():
    """BUG-3: from_dict should accept both 'min_val'/'max_val' and 'min'/'max' keys."""
    # Original spec format with "min" / "max"
    fg_spec = BitFieldGroup.from_dict({
        "name": "priority", "offset": 0, "width": 4, "min": 1, "max": 15
    })
    assert fg_spec.min_val == 1
    assert fg_spec.max_val == 15

    # New format with "min_val" / "max_val"
    fg_new = BitFieldGroup.from_dict({
        "name": "priority", "offset": 0, "width": 4, "min_val": 2, "max_val": 10
    })
    assert fg_new.min_val == 2
    assert fg_new.max_val == 10

    # New format takes precedence over old
    fg_both = BitFieldGroup.from_dict({
        "name": "priority", "offset": 0, "width": 4,
        "min_val": 3, "max_val": 12, "min": 1, "max": 15
    })
    assert fg_both.min_val == 3
    assert fg_both.max_val == 12


def test_bitfield_group_invalid_ranges():
    """min_val/max_val outside capacity should raise ValueError."""
    with pytest.raises(ValueError, match="outside capacity"):
        BitFieldGroup(name="tiny", offset=0, width=2, min_val=0, max_val=5)

    with pytest.raises(ValueError, match="cannot be greater"):
        BitFieldGroup(name="inv", offset=0, width=8, min_val=100, max_val=50)


def test_bitfield_group_negative_offset():
    with pytest.raises(ValueError, match="non-negative"):
        BitFieldGroup(name="bad", offset=-1, width=4)


def test_bitfield_group_serialization_roundtrip():
    fg = BitFieldGroup(name="f1", offset=8, width=4, values={0: "off", 1: "on"}, min_val=0, max_val=15)
    d = fg.to_dict()
    fg2 = BitFieldGroup.from_dict(d)
    assert fg2.name == fg.name
    assert fg2.offset == fg.offset
    assert fg2.width == fg.width
    assert fg2.min_val == fg.min_val
    assert fg2.max_val == fg.max_val
    assert dict(fg2.values) == dict(fg.values)
