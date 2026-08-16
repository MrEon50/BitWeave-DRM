"""Pure bitwise operations engine operating exclusively on BitWord instances."""

from typing import TYPE_CHECKING
from bitweave_drm.core.bitword import BitWord

if TYPE_CHECKING:
    from bitweave_drm.core.rules import BitRule


def apply_and(a: BitWord, b: BitWord) -> BitWord:
    return a & b


def apply_or(a: BitWord, b: BitWord) -> BitWord:
    return a | b


def apply_xor(a: BitWord, b: BitWord) -> BitWord:
    return a ^ b


def apply_not(val: BitWord) -> BitWord:
    return ~val


def extract_field(bits: BitWord, offset: int, width: int) -> int:
    if offset < 0 or width <= 0:
        raise ValueError("Invalid offset or width for field extraction")
    if offset + width > bits.width:
        raise ValueError(f"Field range [{offset}:{offset+width}] exceeds BitWord width {bits.width}")
    
    field_mask = (1 << width) - 1
    return (bits.value >> offset) & field_mask


def inject_field(bits: BitWord, offset: int, width: int, new_val: int) -> BitWord:
    if offset < 0 or width <= 0:
        raise ValueError("Invalid offset or width for field injection")
    if offset + width > bits.width:
        raise ValueError(f"Field range [{offset}:{offset+width}] exceeds BitWord width {bits.width}")
    
    capacity = (1 << width) - 1
    clamped_val = new_val & capacity
    
    field_mask = capacity << offset
    cleared_value = bits.value & ~field_mask
    injected_value = cleared_value | (clamped_val << offset)
    
    return BitWord(injected_value, width_bits=bits.width)


def shift_group_left(bits: BitWord, field_mask: int, steps: int = 1) -> BitWord:
    """Shifts bits strictly within field_mask boundaries to the left, preserving non-masked bits."""
    field_mask &= bits.mask
    sub_val = bits.value & field_mask
    shifted = (sub_val << steps) & field_mask
    cleared = bits.value & ~field_mask
    return BitWord(cleared | shifted, width_bits=bits.width)


def evaluate_rule(context: BitWord, rule: 'BitRule') -> bool:
    """Returns True only if ALL field conditions in rule evaluate to True against context."""
    for field_spec in rule.fields:
        if len(field_spec) == 3:
            mask, expected_value, op = field_spec
        else:
            mask, expected_value = field_spec
            op = "eq"

        masked_val = context.value & mask

        if op in ("eq", "=="):
            if masked_val != expected_value:
                return False
        elif op in ("lte", "<="):
            if masked_val > expected_value:
                return False
        elif op in ("gte", ">="):
            if masked_val < expected_value:
                return False
        elif op in ("ne", "!="):
            if masked_val == expected_value:
                return False
        elif op == "all":
            if masked_val != mask:
                return False
        elif op == "any":
            if masked_val == 0:
                return False
        else:
            raise ValueError(f"Unknown rule comparison operator: '{op}'")

    return True
