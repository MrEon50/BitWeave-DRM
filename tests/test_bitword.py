import pytest
from bitweave_drm.core.bitword import BitWord


def test_bitword_creation_and_masking():
    w = BitWord(0xFFFFFFFF, width_bits=16)
    assert w.width == 16
    assert w.value == 0xFFFF
    assert int(w) == 0xFFFF


def test_bitword_invalid_width():
    with pytest.raises(ValueError):
        BitWord(10, width_bits=24)


def test_bitword_bitwise_ops():
    a = BitWord(0xF0F0, 16)
    b = BitWord(0x0F0F, 16)

    assert (a & b) == BitWord(0x0000, 16)
    assert (a | b) == BitWord(0xFFFF, 16)
    assert (a ^ b) == BitWord(0xFFFF, 16)
    assert (~a) == BitWord(0x0F0F, 16)
    assert (a << 4) == BitWord(0x0F00, 16)
    assert (a >> 4) == BitWord(0x0F0F, 16)


def test_bitword_popcount():
    w = BitWord(0b101101, 32)
    assert w.popcount() == 4


def test_bitword_serialization():
    w = BitWord(0xABCD, 16)
    d = w.to_dict()
    w_restored = BitWord.from_dict(d)
    assert w == w_restored


def test_bitword_immutability():
    """BUG-2: BitWord must block direct attribute mutation after __init__."""
    w = BitWord(0xFF, 32)
    with pytest.raises(AttributeError):
        w.value = 0x00
    with pytest.raises(AttributeError):
        w.width = 64
    with pytest.raises(AttributeError):
        w.mask = 0
    with pytest.raises(AttributeError):
        del w.value


def test_bitword_hash_and_eq():
    """Verify BitWord can be used in sets and dicts."""
    w1 = BitWord(0xFF, 16)
    w2 = BitWord(0xFF, 16)
    w3 = BitWord(0xFF, 32)

    assert w1 == w2
    assert w1 != w3  # Same value, different width
    assert hash(w1) == hash(w2)

    s = {w1, w2, w3}
    assert len(s) == 2  # w1 and w2 should collapse


def test_bitword_width_mismatch_raises():
    """Applying ops across different widths should raise ValueError."""
    a = BitWord(0xFF, 16)
    b = BitWord(0xFF, 32)
    with pytest.raises(ValueError, match="Width mismatch"):
        a & b


def test_bitword_overflow_masking_64bit():
    """Verify 64-bit overflow is correctly masked."""
    w = BitWord(2**64 + 42, width_bits=64)
    assert w.value == 42

    w8 = BitWord(0x1FF, width_bits=8)
    assert w8.value == 0xFF


def test_bitword_int_operand_interop():
    """Verify bitwise operations work seamlessly with native int."""
    w = BitWord(0xF0F0, 16)
    
    # & with int and int & BitWord
    assert (w & 0x0F0F) == BitWord(0x0000, 16)
    assert (0x0F0F & w) == BitWord(0x0000, 16)

    # | with int and int | BitWord
    assert (w | 0x0F0F) == BitWord(0xFFFF, 16)
    assert (0x0F0F | w) == BitWord(0xFFFF, 16)

    # ^ with int and int ^ BitWord
    assert (w ^ 0x0F0F) == BitWord(0xFFFF, 16)
    assert (0x0F0F ^ w) == BitWord(0xFFFF, 16)


def test_bitword_bool_and_format():
    w_zero = BitWord(0, 32)
    w_nonzero = BitWord(42, 32)

    assert bool(w_zero) is False
    assert bool(w_nonzero) is True

    # Test format support
    assert f"{w_nonzero:08X}" == "0000002A"
    assert f"{w_nonzero:b}" == "101010"
