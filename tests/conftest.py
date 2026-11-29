from __future__ import annotations

from typing import Any

import pytest


def variable(name: str, unit: str = "1", domain: str = "real", value: str | None = None) -> dict:
    return {"name": name, "unit": unit, "domain": domain, "value": value}


def model(
    variables: list[dict],
    equations: list[tuple[str, str]],
    goal: str,
    conservation: tuple[tuple[str, str], ...] = (),
) -> dict[str, Any]:
    return {
        "variables": variables,
        "equations": [{"lhs": lhs, "rhs": rhs} for lhs, rhs in equations],
        "conservation": [{"lhs": lhs, "rhs": rhs} for lhs, rhs in conservation],
        "goal": goal,
    }


@pytest.fixture
def simple_model() -> dict:
    return model([variable("x"), variable("a", value="2")], [("x", "a")], "x")
