"""JSON-driven self-describing BitMemory module."""

from typing import Dict, List, Union, Any, Optional
from bitweave_drm.core.bitword import BitWord
from bitweave_drm.core.rules import BitRule
from bitweave_drm.core.engine import extract_field, inject_field, evaluate_rule
from bitweave_drm.memory.schema import ParsedSchema, parse_schema


class BitMemory:
    def __init__(self):
        self._schemas: Dict[str, ParsedSchema] = {}

    def register_schema(self, schema_json: Union[str, Dict]) -> str:
        """Parses, validates, and registers a schema. Returns the schema_id."""
        schema = parse_schema(schema_json)
        self._schemas[schema.schema_id] = schema
        return schema.schema_id

    def get_schema(self, schema_id: str) -> ParsedSchema:
        if schema_id not in self._schemas:
            raise KeyError(f"Schema ID '{schema_id}' is not registered in BitMemory")
        return self._schemas[schema_id]

    def list_schemas(self) -> List[str]:
        return list(self._schemas.keys())

    def read_field(self, schema_id: str, field_name: str, raw_bits: BitWord) -> int:
        schema = self.get_schema(schema_id)
        if field_name not in schema.fields:
            raise KeyError(f"Field '{field_name}' not found in schema '{schema_id}'")
        
        fg = schema.fields[field_name]
        val = extract_field(raw_bits, fg.offset, fg.width)
        return val

    def write_field(self, schema_id: str, field_name: str, raw_bits: BitWord, new_val: int) -> BitWord:
        schema = self.get_schema(schema_id)
        if field_name not in schema.fields:
            raise KeyError(f"Field '{field_name}' not found in schema '{schema_id}'")
        
        fg = schema.fields[field_name]
        if not fg.validate_value(new_val):
            raise ValueError(f"Value {new_val} is invalid for field '{field_name}' (capacity max={fg.capacity()})")
        
        return inject_field(raw_bits, fg.offset, fg.width, new_val)

    def read_all_fields(self, schema_id: str, raw_bits: BitWord) -> Dict[str, int]:
        schema = self.get_schema(schema_id)
        res = {}
        for name, fg in schema.fields.items():
            res[name] = extract_field(raw_bits, fg.offset, fg.width)
        return res

    def evaluate_bound(self, context: BitWord, rule: BitRule) -> bool:
        """Evaluates rule against context using core bitwise evaluation engine."""
        return evaluate_rule(context, rule)

    def create_rules_from_bindings(self, schema_id: str) -> List[BitRule]:
        """Auto-generates BitRule instances from schema rule_bindings."""
        schema = self.get_schema(schema_id)
        rules = []

        for binding in schema.rule_bindings:
            fg = schema.fields[binding.matches_field]
            
            if binding.expected_value is not None:
                mask = fg.mask
                expected = (binding.expected_value & fg.capacity()) << fg.offset
                rule = BitRule(
                    rid=binding.rule_id,
                    fields=[(mask, expected, "eq")],
                    polarity=1  # Default to expand for match rule
                )
                rules.append(rule)

            elif binding.max_safe is not None:
                # Protection threshold rule: satisfied when value <= max_safe
                mask = fg.mask
                expected_max = (binding.max_safe & fg.capacity()) << fg.offset
                rule = BitRule(
                    rid=binding.rule_id,
                    fields=[(mask, expected_max, "lte")],
                    polarity=-1  # Default to protect for threshold safety rule
                )
                rules.append(rule)

        return rules

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schemas": {sid: s.to_dict() for sid, s in self._schemas.items()}
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> 'BitMemory':
        mem = cls()
        for sid, s_dict in d.get("schemas", {}).items():
            mem.register_schema(s_dict)
        return mem
