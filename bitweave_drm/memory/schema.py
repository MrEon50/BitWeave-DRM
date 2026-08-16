"""JSON Schema parsing, validation, and layout compilation."""

import json
from dataclasses import dataclass
from typing import Dict, List, Optional, Union
from bitweave_drm.core.bitword import BitWord
from bitweave_drm.core.fields import BitFieldGroup


class SchemaValidationError(Exception):
    """Raised when JSON schema validation fails."""
    pass


@dataclass(frozen=True)
class RuleBinding:
    rule_id: str
    matches_field: str
    expected_value: Optional[int] = None
    max_safe: Optional[int] = None

    def to_dict(self) -> Dict:
        res = {
            "rule_id": self.rule_id,
            "matches_field": self.matches_field
        }
        if self.expected_value is not None:
            res["expected_value"] = self.expected_value
        if self.max_safe is not None:
            res["max_safe"] = self.max_safe
        return res

    @classmethod
    def from_dict(cls, d: Dict) -> 'RuleBinding':
        return cls(
            rule_id=d["rule_id"],
            matches_field=d["matches_field"],
            expected_value=d.get("expected_value"),
            max_safe=d.get("max_safe")
        )


@dataclass(frozen=True)
class ParsedSchema:
    schema_id: str
    width: int
    fields: Dict[str, BitFieldGroup]
    rule_bindings: List[RuleBinding]
    composite_mask: int

    def to_dict(self) -> Dict:
        return {
            "schema_id": self.schema_id,
            "width": self.width,
            "fields": [f.to_dict() for f in self.fields.values()],
            "rule_bindings": [b.to_dict() for b in self.rule_bindings]
        }

    @classmethod
    def from_dict(cls, d: Dict) -> 'ParsedSchema':
        return parse_schema(d)


def parse_schema(raw_schema: Union[str, Dict]) -> ParsedSchema:
    """Parses and thoroughly validates a bit memory JSON schema."""
    if isinstance(raw_schema, str):
        try:
            data = json.loads(raw_schema)
        except json.JSONDecodeError as e:
            raise SchemaValidationError(f"Invalid JSON string: {e}")
    elif isinstance(raw_schema, dict):
        data = raw_schema
    else:
        raise SchemaValidationError(f"Expected dict or JSON string, got {type(raw_schema)}")

    if "schema_id" not in data or not isinstance(data["schema_id"], str):
        raise SchemaValidationError("Schema must contain a string 'schema_id'")

    width = data.get("width")
    if width not in BitWord.VALID_WIDTHS:
        raise SchemaValidationError(f"Width must be one of {sorted(list(BitWord.VALID_WIDTHS))}, got {width}")

    fields_raw = data.get("fields", [])
    if not isinstance(fields_raw, list):
        raise SchemaValidationError("'fields' must be a list")

    parsed_fields: Dict[str, BitFieldGroup] = {}
    composite_mask = 0

    for f_data in fields_raw:
        try:
            fg = BitFieldGroup.from_dict(f_data)
        except Exception as e:
            raise SchemaValidationError(f"Error parsing field {f_data.get('name')}: {e}")

        if fg.name in parsed_fields:
            raise SchemaValidationError(f"Duplicate field name '{fg.name}' in schema")

        if fg.offset + fg.width > width:
            raise SchemaValidationError(
                f"Field '{fg.name}' (offset={fg.offset}, width={fg.width}) exceeds schema width {width}"
            )

        # Check for bit overlap with previously parsed fields
        if composite_mask & fg.mask:
            # Overlap detected, find colliding field
            for existing_fg in parsed_fields.values():
                if existing_fg.mask & fg.mask:
                    raise SchemaValidationError(
                        f"Field '{fg.name}' overlaps with field '{existing_fg.name}'"
                    )

        # Validate that values keys are within field capacity
        for val_key in fg.values:
            if val_key < 0 or val_key > fg.capacity():
                raise SchemaValidationError(
                    f"Field '{fg.name}' has value key {val_key} outside capacity [0, {fg.capacity()}]"
                )

        composite_mask |= fg.mask
        parsed_fields[fg.name] = fg

    bindings_raw = data.get("rule_bindings", [])
    parsed_bindings: List[RuleBinding] = []

    for b_data in bindings_raw:
        try:
            rb = RuleBinding.from_dict(b_data)
        except Exception as e:
            raise SchemaValidationError(f"Error parsing rule binding {b_data}: {e}")

        if rb.matches_field not in parsed_fields:
            raise SchemaValidationError(
                f"Rule binding '{rb.rule_id}' references unknown field '{rb.matches_field}'"
            )
        
        target_fg = parsed_fields[rb.matches_field]
        if rb.expected_value is not None:
            if rb.expected_value < 0 or rb.expected_value > target_fg.capacity():
                raise SchemaValidationError(
                    f"Rule binding '{rb.rule_id}' has expected_value {rb.expected_value} "
                    f"outside capacity [0, {target_fg.capacity()}] for field '{target_fg.name}'"
                )
        if rb.max_safe is not None:
            if rb.max_safe < 0 or rb.max_safe > target_fg.capacity():
                raise SchemaValidationError(
                    f"Rule binding '{rb.rule_id}' has max_safe {rb.max_safe} "
                    f"outside capacity [0, {target_fg.capacity()}] for field '{target_fg.name}'"
                )

        parsed_bindings.append(rb)

    return ParsedSchema(
        schema_id=data["schema_id"],
        width=width,
        fields=parsed_fields,
        rule_bindings=parsed_bindings,
        composite_mask=composite_mask
    )
