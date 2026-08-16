"""Self-describing bit slice metadata container."""

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Dict, Mapping, Optional


@dataclass(frozen=True)
class BitFieldGroup:
    name: str
    offset: int
    width: int
    values: Mapping[int, str] = field(default_factory=dict)
    min_val: Optional[int] = None
    max_val: Optional[int] = None
    mask: int = field(init=False)

    def __post_init__(self):
        if self.offset < 0:
            raise ValueError(f"Offset must be non-negative, got {self.offset}")
        if self.width <= 0:
            raise ValueError(f"Width must be positive, got {self.width}")
        
        computed_mask = ((1 << self.width) - 1) << self.offset
        object.__setattr__(self, 'mask', computed_mask)

        # Freeze mapping of values if it is a dict
        if isinstance(self.values, dict):
            object.__setattr__(self, 'values', MappingProxyType(dict(self.values)))

        # Validate range constraints
        max_possible = (1 << self.width) - 1
        if self.min_val is not None and (self.min_val < 0 or self.min_val > max_possible):
            raise ValueError(f"min_val {self.min_val} outside capacity range [0, {max_possible}] for field {self.name}")
        if self.max_val is not None and (self.max_val < 0 or self.max_val > max_possible):
            raise ValueError(f"max_val {self.max_val} outside capacity range [0, {max_possible}] for field {self.name}")
        if self.min_val is not None and self.max_val is not None and self.min_val > self.max_val:
            raise ValueError(f"min_val {self.min_val} cannot be greater than max_val {self.max_val}")

    def validate_value(self, val: int) -> bool:
        if val < 0 or val > self.capacity():
            return False
        if self.min_val is not None and val < self.min_val:
            return False
        if self.max_val is not None and val > self.max_val:
            return False
        return True

    def capacity(self) -> int:
        return (1 << self.width) - 1

    def to_dict(self) -> Dict:
        return {
            "name": self.name,
            "offset": self.offset,
            "width": self.width,
            "values": {str(k): v for k, v in self.values.items()},
            "min_val": self.min_val,
            "max_val": self.max_val
        }

    @classmethod
    def from_dict(cls, d: Dict) -> 'BitFieldGroup':
        raw_vals = d.get("values", {})
        converted_vals = {int(k): str(v) for k, v in raw_vals.items()}
        return cls(
            name=d["name"],
            offset=d["offset"],
            width=d["width"],
            values=converted_vals,
            min_val=d.get("min_val", d.get("min")),
            max_val=d.get("max_val", d.get("max"))
        )

