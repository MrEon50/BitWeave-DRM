import pytest
from bitweave_drm.core.bitword import BitWord
from bitweave_drm.core.fields import BitFieldGroup
from bitweave_drm.core.rules import BitRule
from bitweave_drm.core.engine import (
    extract_field,
    inject_field,
    shift_group_left,
    evaluate_rule
)


def test_extract_and_inject_field():
    # BitWord: 32 bits
    # Field: offset=8, width=4 (mask: 0x0F00)
    w = BitWord(0x12345678, 32)
    
    extracted = extract_field(w, offset=8, width=4)
    assert extracted == 6  # 0x6 in 0x12345678 at bits 8-11

    # Inject 0xF into offset=8, width=4
    w_new = inject_field(w, offset=8, width=4, new_val=0xF)
    assert w_new.value == 0x12345F78
    assert extract_field(w_new, offset=8, width=4) == 0xF


def test_shift_group_left():
    w = BitWord(0x0000000F, 32)
    shifted = shift_group_left(w, field_mask=0x000000FF, steps=2)
    assert shifted.value == 0x0000003C


def test_evaluate_rule():
    rule = BitRule(rid="r1", fields=[(0xFF, 0x42), (0xFF00, 0x1200)])
    
    # Matching context
    ctx_pass = BitWord(0x00001242, 32)
    assert evaluate_rule(ctx_pass, rule) is True

    # Non-matching context
    ctx_fail = BitWord(0x00001243, 32)
    assert evaluate_rule(ctx_fail, rule) is False
