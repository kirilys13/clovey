"""Load the versioned formula and constant records bundled in the package."""

from __future__ import annotations

import json
from importlib.resources import files
from typing import Any

from ._model import CalculationError, Constant, Field, Formula, FormulaEvidence, Quantity, Source


def _records(filename: str, key: str) -> list[dict[str, Any]]:
    data = json.loads(files("clovey").joinpath(filename).read_text(encoding="utf-8"))
    if data["schema_version"] != 1:
        raise RuntimeError(f"Unsupported registry version in {filename}.")
    entries: list[dict[str, Any]] = data[key]
    if len({entry["id"] for entry in entries}) != len(entries):
        raise RuntimeError(f"Duplicate ids in {filename}.")
    return entries


_FORMULAS = {
    entry["id"]: Formula(
        id=entry["id"],
        version=entry["version"],
        name=entry["name"],
        equation=entry["equation"],
        inputs=tuple(Field(**item) for item in entry["inputs"]),
        outputs=tuple(Field(**item) for item in entry["outputs"]),
        assumptions=tuple(entry["assumptions"]),
        applicability=tuple(entry["applicability"]),
        sources=tuple(Source(**source) for source in entry["sources"]),
        status=entry["status"],
        evidence=FormulaEvidence(**entry["evidence"]),
    )
    for entry in _records("formulas.json", "formulas")
}

_CONSTANTS = {
    entry["id"]: Constant(
        id=entry["id"],
        name=entry["name"],
        quantity=Quantity(entry["value"], entry["unit"]),
        dimension=entry["dimension"],
        year=entry["year"],
        time_scale=entry["time_scale"],
        note=entry["note"],
        source=Source(**entry["source"]),
    )
    for entry in _records("constants.json", "constants")
}


def formula(formula_id: str) -> Formula:
    """Return the immutable record for a formula id."""
    try:
        return _FORMULAS[formula_id]
    except KeyError:
        raise CalculationError("unknown_formula", f"Unknown formula {formula_id!r}.") from None


def list_formulas() -> tuple[Formula, ...]:
    return tuple(_FORMULAS.values())


def constant(constant_id: str) -> Constant:
    """Return a reference constant together with its source and convention."""
    try:
        return _CONSTANTS[constant_id]
    except KeyError:
        raise CalculationError("unknown_constant", f"Unknown constant {constant_id!r}.") from None


def list_constants() -> tuple[Constant, ...]:
    return tuple(_CONSTANTS.values())
