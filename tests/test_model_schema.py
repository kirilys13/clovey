from __future__ import annotations

import json
import re
import runpy
from importlib import util
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from model_schema import JSON_SCHEMA, validate_structure


def _field(kind: str) -> dict:
    fields = JSON_SCHEMA["properties"]
    if kind == "expression":
        return fields["equations"]["items"]["properties"]["lhs"]
    return fields["variables"]["items"]["properties"]["value"]["anyOf"][0]


@pytest.mark.parametrize(("kind", "limit"), [("expression", 240), ("decimal", 24)])
def test_boundaries_in_schema_and_in_the_converter_pattern(kind: str, limit: int) -> None:
    field = _field(kind)
    validator = Draft202012Validator(field)
    pattern = re.compile(field["pattern"])
    assert field["maxLength"] == limit
    assert validator.is_valid("1" * limit)
    assert not validator.is_valid("1" * (limit + 1))
    assert pattern.fullmatch("1" * limit)
    assert not pattern.fullmatch("1" * (limit + 1))


@pytest.mark.parametrize(
    "template",
    [
        "{}",
        "-{}",
        "+{}",
        "{}.3",
        "-{}.3",
        "{}E2",
        "{}e-2",
        "-{}E+2",
        "{}.3E2",
        "{}.3e-2",
        "+{}.3e+2",
    ],
)
def test_decimal_pattern_budgets_every_sign_and_separator(template: str) -> None:
    pattern = re.compile(_field("decimal")["pattern"])
    filled = 24 - len(template.format(""))
    assert pattern.fullmatch(template.format("1" * filled))
    assert not pattern.fullmatch(template.format("1" * (filled + 1)))


def test_decimal_pattern_allows_digits_to_fill_any_part_of_the_budget() -> None:
    pattern = re.compile(_field("decimal")["pattern"])
    # The signs, point and exponent marker take four positions. Distribute
    # the other twenty positions between integer, fraction and exponent.
    for integer_digits in range(1, 19):
        for fraction_digits in range(1, 20 - integer_digits):
            exponent_digits = 20 - integer_digits - fraction_digits
            text = "+" + "1" * integer_digits + "." + "2" * fraction_digits
            text += "e-" + "0" * exponent_digits
            assert pattern.fullmatch(text)
            assert not pattern.fullmatch(text + "0")


@pytest.mark.parametrize(
    "text", ["", ".5", "1.", ".", "--1", "1e", "1e+", "1..1", "1 2", "١", "1\n"]
)
def test_schema_rejects_invalid_decimal_text(text: str) -> None:
    assert not Draft202012Validator(_field("decimal")).is_valid(text)


@pytest.mark.parametrize("text", ["x\t+1", "x\n", "x\r\n", "x^2", "é", "x\u00a0+1"])
def test_schema_rejects_characters_outside_expression_alphabet(
    text: str, simple_model: dict
) -> None:
    simple_model["equations"][0]["rhs"] = text
    with pytest.raises(ValueError, match=r"\$\.equations\[0\]\.rhs"):
        validate_structure(simple_model)


def test_schema_is_valid_and_requires_the_original_shape(simple_model: dict) -> None:
    Draft202012Validator.check_schema(JSON_SCHEMA)
    validate_structure(simple_model)
    simple_model["ignored"] = True
    with pytest.raises(ValueError, match="Additional properties"):
        validate_structure(simple_model)
    del simple_model["ignored"]
    del simple_model["goal"]
    with pytest.raises(ValueError, match="'goal' is a required property"):
        validate_structure(simple_model)


_LLAMA = util.find_spec("llama_cpp")


@pytest.mark.skipif(_LLAMA is None, reason="Optional llama-cpp-python converter is not installed")
def test_optional_llama_converter_uses_bounded_patterns() -> None:
    assert _LLAMA and _LLAMA.origin
    # The converter is pure Python. Load it without importing the GPU/native backend.
    source = Path(_LLAMA.origin).with_name("llama_grammar.py")
    grammar = runpy.run_path(str(source))["LlamaGrammar"]

    def convert(schema: dict) -> str:
        return grammar.from_json_schema(json.dumps(schema), verbose=False)._grammar

    for kind, unbounded in [
        ("expression", r"^[-+.* /()A-Za-z0-9_]+$"),
        ("decimal", r"^[+-]?[0-9]+([.][0-9]+)?([eE][+-]?[0-9]+)?$"),
    ]:
        old = {**_field(kind), "pattern": unbounded}
        assert convert(_field(kind)) != convert(old)
    assert "root ::=" in convert(JSON_SCHEMA)
