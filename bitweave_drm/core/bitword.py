"""Fixed-width integer container with automatic mask validation.

BitWord is an immutable container – all bitwise operations return new instances.
Direct attribute mutation is blocked after initialization.
"""

from typing import Any, Dict, Union


class BitWord:
    __slots__ = ('value', 'width', 'mask')
    VALID_WIDTHS = frozenset({8, 16, 32, 64})

    def __init__(self, value: int, width_bits: int = 32):
        if width_bits not in self.VALID_WIDTHS:
            raise ValueError(f"Width must be one of {sorted(list(self.VALID_WIDTHS))}, got {width_bits}")
        object.__setattr__(self, 'width', width_bits)
        object.__setattr__(self, 'mask', (1 << width_bits) - 1)
        object.__setattr__(self, 'value', value & self.mask)

    def __setattr__(self, name: str, value: Any) -> None:
        raise AttributeError(
            f"BitWord is immutable. Cannot set attribute '{name}'. "
            "Use bitwise operations to create new instances."
        )

    def __delattr__(self, name: str) -> None:
        raise AttributeError("BitWord is immutable. Cannot delete attributes.")

    def apply(self, op: str, other: Union['BitWord', int]) -> 'BitWord':
        if isinstance(other, BitWord):
            if self.width != other.width:
                raise ValueError(f"Width mismatch: {self.width} vs {other.width}")
            other_val = other.value
        elif isinstance(other, int):
            other_val = other & self.mask
        else:
            raise TypeError(f"Unsupported operand type for BitWord.{op}: {type(other).__name__}")

        if op == '&' or op == 'and':
            res = self.value & other_val
        elif op == '|' or op == 'or':
            res = self.value | other_val
        elif op == '^' or op == 'xor':
            res = self.value ^ other_val
        else:
            raise ValueError(f"Unsupported operation: {op}")

        return BitWord(res, self.width)

    def popcount(self) -> int:
        """Returns the number of set bits (Hamming weight)."""
        return self.value.bit_count()

    def to_dict(self) -> Dict[str, Any]:
        return {
            'value': self.value,
            'width': self.width
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> 'BitWord':
        return cls(value=d['value'], width_bits=d.get('width', 32))

    def __and__(self, other: Union['BitWord', int]) -> 'BitWord':
        return self.apply('&', other)

    def __rand__(self, other: int) -> 'BitWord':
        return self.apply('&', other)

    def __or__(self, other: Union['BitWord', int]) -> 'BitWord':
        return self.apply('|', other)

    def __ror__(self, other: int) -> 'BitWord':
        return self.apply('|', other)

    def __xor__(self, other: Union['BitWord', int]) -> 'BitWord':
        return self.apply('^', other)

    def __rxor__(self, other: int) -> 'BitWord':
        return self.apply('^', other)

    def __invert__(self) -> 'BitWord':
        return BitWord((~self.value) & self.mask, self.width)

    def __lshift__(self, n: int) -> 'BitWord':
        return BitWord((self.value << n) & self.mask, self.width)

    def __rshift__(self, n: int) -> 'BitWord':
        return BitWord(self.value >> n, self.width)

    def __eq__(self, other: Any) -> bool:
        if isinstance(other, BitWord):
            return self.value == other.value and self.width == other.width
        return False

    def __bool__(self) -> bool:
        return self.value != 0

    def __str__(self) -> str:
        return self.__repr__()

    def __format__(self, format_spec: str) -> str:
        if not format_spec:
            return self.__repr__()
        return format(self.value, format_spec)

    def __hash__(self) -> int:
        return hash((self.value, self.width))

    def __int__(self) -> int:
        return self.value

    def __repr__(self) -> str:
        hex_digits = self.width // 4
        return f"BitWord(0x{self.value:0{hex_digits}X}, width={self.width})"
