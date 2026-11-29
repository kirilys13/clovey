"""Shared contract for grammar-constrained generation and CPU validation."""

from jsonschema import Draft202012Validator

from model_syntax import DECIMAL_LIMIT, DECIMAL_PATTERN, EXPRESSION_LIMIT, EXPRESSION_PATTERN

UNITS = ("1", "kg", "m", "s", "m/s", "m/s^2", "J", "N", "Hz", "rad")
DOMAINS = ("real", "complex", "nonnegative", "positive")


def _record(fields: dict) -> dict:
    return {
        "type": "object",
        "properties": fields,
        "required": list(fields),
        "additionalProperties": False,
    }


def _array(items: dict, minimum: int, maximum: int) -> dict:
    return {"type": "array", "items": items, "minItems": minimum, "maxItems": maximum}


_NAME = {"type": "string", "pattern": "^[A-Za-z][A-Za-z0-9_]{0,23}$", "maxLength": 24}


def _bounded_text(pattern: str, maximum: int) -> dict:
    # JSON Schema uses regex search, where $ can match before a final newline.
    # The grammar already requires a closing quote at the end of the pattern.
    return {
        "type": "string",
        "pattern": pattern,
        "maxLength": maximum,
        "not": {"pattern": r"[\r\n]"},
    }


_DECIMAL = _bounded_text(DECIMAL_PATTERN, DECIMAL_LIMIT)
_VARIABLE = _record(
    {
        "name": _NAME,
        "unit": {"enum": list(UNITS)},
        "domain": {"enum": list(DOMAINS)},
        "value": {"anyOf": [_DECIMAL, {"type": "null"}]},
    }
)
_EXPRESSION = _bounded_text(EXPRESSION_PATTERN, EXPRESSION_LIMIT)
_EQUALITY = _record({"lhs": _EXPRESSION, "rhs": _EXPRESSION})
JSON_SCHEMA = _record(
    {
        "variables": _array(_VARIABLE, 1, 8),
        "equations": _array(_EQUALITY, 1, 8),
        "conservation": _array(_EQUALITY, 0, 4),
        "goal": _NAME,
    }
)
_VALIDATOR = Draft202012Validator(JSON_SCHEMA)
_DEPTH_ERROR = "$: Model exceeds the supported nesting depth."


class ModelDepthError(ValueError):
    """The input is too deeply nested for safe schema diagnostics."""


def _check_container_depth(value: object, remaining: int) -> None:
    if isinstance(value, dict):
        children = iter(value.values())
    elif isinstance(value, (list, tuple)):
        children = iter(value)
    else:
        return

    if remaining == 0:
        raise ModelDepthError(_DEPTH_ERROR)
    for child in children:
        _check_container_depth(child, remaining - 1)


def validate_structure(model: object) -> None:
    """Raise ValueError with the first failing JSON path and a bounded diagnostic."""
    try:
        # The schema allows a root object, arrays of records, then scalar fields.
        # Reject deeper containers before jsonschema can render them in a message.
        _check_container_depth(model, remaining=3)
        error = next(_VALIDATOR.iter_errors(model), None)
        if error:
            raise ValueError(f"{error.json_path}: {error.message[:350]}")
    except RecursionError:
        raise ModelDepthError(_DEPTH_ERROR) from None
