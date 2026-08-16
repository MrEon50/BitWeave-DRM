"""BitWeave DRM – Self-Describing Bitwise Rule Matrix with Adaptive Memory."""

from bitweave_drm.core.bitword import BitWord
from bitweave_drm.core.fields import BitFieldGroup
from bitweave_drm.core.engine import (
    apply_and,
    apply_or,
    apply_xor,
    apply_not,
    extract_field,
    inject_field,
    shift_group_left,
    evaluate_rule
)
from bitweave_drm.core.rules import (
    BitRule,
    OP_EQ,
    OP_LTE,
    OP_GTE,
    OP_NE,
    OP_ALL,
    OP_ANY
)
from bitweave_drm.memory.schema import ParsedSchema, RuleBinding, parse_schema, SchemaValidationError
from bitweave_drm.memory.memory import BitMemory
from bitweave_drm.adaptive.chaos import DeterministicLCG
from bitweave_drm.adaptive.tracker import BitSatisfactionTracker
from bitweave_drm.adaptive.governor import BitGovernor
from bitweave_drm.adaptive.entropy import EntropyMonitor
from bitweave_drm.core.file_mapper import FileMapper, map_file_quick, analyze_file_structure
from bitweave_drm.persistence.state import StateManager, SystemSnapshot
from bitweave_drm.drm import BitWeaveDRM

__version__ = "0.1.0"

__all__ = [
    "BitWord",
    "BitFieldGroup",
    "apply_and",
    "apply_or",
    "apply_xor",
    "apply_not",
    "extract_field",
    "inject_field",
    "shift_group_left",
    "evaluate_rule",
    "BitRule",
    "OP_EQ",
    "OP_LTE",
    "OP_GTE",
    "OP_NE",
    "OP_ALL",
    "OP_ANY",
    "ParsedSchema",
    "RuleBinding",
    "parse_schema",
    "SchemaValidationError",
    "BitMemory",
    "DeterministicLCG",
    "BitSatisfactionTracker",
    "BitGovernor",
    "EntropyMonitor",
    "FileMapper",
    "map_file_quick",
    "analyze_file_structure",
    "StateManager",
    "SystemSnapshot",
    "BitWeaveDRM",
]
