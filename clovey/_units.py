"""Conversion to the numeric SI quantities declared by the formula registry."""

from __future__ import annotations

import math
from numbers import Real

import pint
from pint.errors import DimensionalityError, PintError

from ._model import CalculationError, Field, Quantity

_UNITS: pint.UnitRegistry[float] = pint.UnitRegistry()
_RATIO_UNITS = {"dimensionless", "1", "%", "percent"}


def normalize(field: Field, quantity: Quantity) -> Quantity:
    value = quantity.value
    if isinstance(value, bool) or not isinstance(value, Real):
        raise CalculationError("invalid_inputs", f"{field.id} requires a finite real number.")
    try:
        number = float(value)
    except OverflowError:
        raise CalculationError(
            "numeric_range", f"{field.id} exceeds floating-point range."
        ) from None
    if not math.isfinite(number):
        raise CalculationError("invalid_inputs", f"{field.id} requires a finite real number.")
    unit = quantity.unit
    if not isinstance(unit, str) or not unit.strip() or len(unit) > 96:
        raise CalculationError("invalid_unit", f"{field.id} requires a unit string.")
    unit = unit.strip()
    if field.dimension == "dimensionless" and unit not in _RATIO_UNITS:
        raise CalculationError("dimension_mismatch", f"{field.id} requires a ratio or percent.")
    try:
        source = _UNITS.Unit(unit)
        converted = float(_UNITS.Quantity(number, source).to(field.unit).magnitude)
    except DimensionalityError:
        raise CalculationError(
            "dimension_mismatch", f"{field.id} requires a unit compatible with {field.unit}."
        ) from None
    except (PintError, TypeError, ValueError, AssertionError) as error:
        raise CalculationError(
            "invalid_unit", f"Unsupported unit for {field.id}: {unit!r}."
        ) from error
    except ArithmeticError as error:
        raise CalculationError("numeric_range", f"{field.id} exceeds conversion range.") from error
    if not math.isfinite(converted) or (number != 0 and converted == 0):
        raise CalculationError("numeric_range", f"{field.id} exceeds conversion range.")
    return Quantity(converted, field.unit)
