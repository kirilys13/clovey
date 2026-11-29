"""Text syntax shared by the model schema and exact expression parser."""

from __future__ import annotations

import re
from itertools import product

EXPRESSION_LIMIT = 240
DECIMAL_LIMIT = 24

EXPRESSION_PATTERN = rf"^[-+.* /()A-Za-z0-9_]{{1,{EXPRESSION_LIMIT}}}$"
EXPRESSION_TEXT = re.compile(EXPRESSION_PATTERN)

_DIGIT = "[0-9]"
_SIGN = "[+-]"
_POINT = "[.]"
_EXPONENT = "[eE]"

# Python-style expression literals also allow .5 and 5. The schema has always
# required digits on both sides of a decimal point in declared values.
NUMBER_LITERAL = re.compile(
    rf"{_SIGN}?(?:{_DIGIT}+(?:{_POINT}{_DIGIT}*)?|{_POINT}{_DIGIT}+)"
    rf"(?:{_EXPONENT}({_SIGN}?{_DIGIT}+))?"
)


def _digit_runs(budget: int, separators: tuple[str, ...]) -> str:
    if not separators:
        return rf"{_DIGIT}{{1,{budget}}}"

    # Leave at least one digit for every later run. Each alternative fixes the
    # current run length so the final run can use the exact remaining budget.
    separator, rest = separators[0], separators[1:]
    alternatives = (
        rf"{_DIGIT}{{{length}}}{separator}{_digit_runs(budget - length, rest)}"
        for length in range(1, budget - len(separators) + 1)
    )
    return f"({'|'.join(alternatives)})"


def _decimal_pattern() -> str:
    # The llama grammar converter uses the pattern alone. Its subset supports
    # bounded repeats and groups, and has no lookahead for a whole-string cap.
    alternatives = []
    for sign, point, exponent in product(
        ((), (_SIGN,)), ((), (_POINT,)), ((), (_EXPONENT,), (_EXPONENT, _SIGN))
    ):
        separators = tuple("".join(tokens) for tokens in (point, exponent) if tokens)
        budget = DECIMAL_LIMIT - len(sign) - len(point) - len(exponent)
        alternatives.append("".join(sign) + _digit_runs(budget, separators))
    return f"^({'|'.join(alternatives)})$"


DECIMAL_PATTERN = _decimal_pattern()
