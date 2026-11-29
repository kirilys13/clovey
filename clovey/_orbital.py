"""Analytic two-body calculations and construction of result passports."""

from __future__ import annotations

import math
from collections.abc import Callable
from types import MappingProxyType

from ._checks import (
    circular_check,
    escape_check,
    period_check,
    rocket_check,
    transfer_check,
    unverified,
    vis_viva_check,
)
from ._model import CalculationError, Constant, Quantity, ResultPassport, Verification
from ._registry import constant, formula, list_formulas
from ._units import normalize


def _range_error() -> CalculationError:
    return CalculationError("numeric_range", "The result is outside floating-point range.")


def _outside(message: str) -> CalculationError:
    return CalculationError("outside_applicability", message)


def _positive_result(value: float) -> float:
    if value <= 0 or not math.isfinite(value):
        raise _range_error()
    return value


def _surface(radius: float, values: dict[str, float], *, allow_surface: bool = False) -> None:
    reference = values.get("central_body_radius")
    if reference is not None and (
        radius < reference or (radius == reference and not allow_surface)
    ):
        raise _outside("The orbital radius or periapsis must clear the reference surface.")


def _speed_scale(mu: float, radius: float) -> float:
    return _positive_result(math.sqrt(mu) / math.sqrt(radius))


def _rocket(values: dict[str, float]) -> dict[str, float]:
    initial, final = values["initial_mass"], values["final_mass"]
    if initial < final:
        raise _outside("Initial mass must be at least as large as final mass.")
    if initial == final:
        return {"delta_v": 0.0}
    relative_loss = (initial - final) / final
    logarithm = (
        math.log1p(relative_loss)
        if math.isfinite(relative_loss)
        else math.log(initial) - math.log(final)
    )
    return {"delta_v": _positive_result(values["exhaust_velocity"] * logarithm)}


def _circular(values: dict[str, float]) -> dict[str, float]:
    radius = values["radius"]
    _surface(radius, values)
    return {"speed": _speed_scale(values["mu"], radius)}


def _escape(values: dict[str, float]) -> dict[str, float]:
    radius = values["radius"]
    _surface(radius, values, allow_surface=True)
    return {"speed": _positive_result(math.sqrt(2) * _speed_scale(values["mu"], radius))}


def _vis_viva(values: dict[str, float]) -> dict[str, float]:
    mu, radius, a = (values[key] for key in ("mu", "radius", "semi_major_axis"))
    fraction = radius / a
    if fraction >= 2:
        raise _outside(
            "For a bound orbit, the radius must be smaller than twice the semimajor axis."
        )
    # This is the largest possible periapsis of an ellipse through the stated radius.
    _surface(min(radius, a - (radius - a)), values)
    speed = _speed_scale(mu, radius) * math.sqrt(2 - fraction)
    # Try division first near underflow and halve first near overflow.
    energy = mu / a
    energy = energy / 2 if math.isfinite(energy) else (mu / 2) / a
    return {"speed": _positive_result(speed), "specific_energy": -_positive_result(energy)}


def _period(values: dict[str, float]) -> dict[str, float]:
    mu, a, e = (values[key] for key in ("mu", "semi_major_axis", "eccentricity"))
    if not 0 <= e < 1:
        raise _outside("Orbital period requires eccentricity in [0, 1) for a bound orbit.")
    _surface(a * (1 - e), values)
    return {"period": _positive_result(math.tau * (a / _speed_scale(mu, a)))}


def _transfer_axis(r1: float, r2: float) -> float:
    low, high = sorted((r1, r2))
    return low + (high - low) / 2


def _hohmann(values: dict[str, float]) -> dict[str, float]:
    mu, r1, r2 = (values[key] for key in ("mu", "departure_radius", "arrival_radius"))
    _surface(min(r1, r2), values)
    if r1 == r2:
        return {
            "departure_delta_v": 0.0,
            "arrival_delta_v": 0.0,
            "total_delta_v": 0.0,
            "transfer_time": 0.0,
        }
    a = _transfer_axis(r1, r2)
    relative_change = max(-1.0, min(1.0, ((r2 - r1) / a) / 2))
    # Rationalize sqrt(1+x)-1 to retain accuracy for nearby radii.
    first = _speed_scale(mu, r1) * (relative_change / (math.sqrt(1 + relative_change) + 1))
    second = _speed_scale(mu, r2) * (relative_change / (math.sqrt(1 - relative_change) + 1))
    if first == 0 or second == 0:
        raise _range_error()
    return {
        "departure_delta_v": first,
        "arrival_delta_v": second,
        "total_delta_v": abs(first) + abs(second),
        "transfer_time": _positive_result(math.pi * (a / _speed_scale(mu, a))),
    }


_SOLVERS: dict[str, Callable[[dict[str, float]], dict[str, float]]] = {
    "rocket_equation": _rocket,
    "circular_speed": _circular,
    "escape_speed": _escape,
    "vis_viva": _vis_viva,
    "orbital_period": _period,
    "hohmann_transfer": _hohmann,
}

if _SOLVERS.keys() != {entry.id for entry in list_formulas()}:
    raise RuntimeError("Formula registry and solver ids disagree.")


def _result_check(
    formula_id: str, values: dict[str, float], outputs: dict[str, float]
) -> Verification:
    if formula_id == "rocket_equation":
        return rocket_check(
            values["initial_mass"],
            values["final_mass"],
            values["exhaust_velocity"],
            outputs["delta_v"],
        )
    mu = values["mu"]
    if formula_id == "circular_speed":
        return circular_check(mu, values["radius"], outputs["speed"])
    if formula_id == "escape_speed":
        return escape_check(mu, values["radius"], outputs["speed"])
    if formula_id == "vis_viva":
        return vis_viva_check(
            mu,
            values["semi_major_axis"],
            values["radius"],
            outputs["speed"],
            outputs["specific_energy"],
        )
    if formula_id == "orbital_period":
        return period_check(
            mu, values["semi_major_axis"], values["eccentricity"], outputs["period"]
        )
    r1, r2 = values["departure_radius"], values["arrival_radius"]
    return transfer_check(mu, _transfer_axis(r1, r2), r1, r2, outputs)


def calculate(
    formula_id: str, /, *, verify: bool = True, **inputs: Quantity | Constant
) -> ResultPassport:
    """Calculate one registered formula with explicit units and an evidence passport."""
    entry = formula(formula_id)
    if not isinstance(verify, bool):
        raise CalculationError("invalid_inputs", "verify requires a boolean.")
    fields = {field.id: field for field in entry.inputs}
    missing = {field.id for field in entry.inputs if not field.optional} - inputs.keys()
    unexpected = inputs.keys() - fields.keys()
    if missing or unexpected:
        details = []
        if missing:
            details.append("missing " + ", ".join(sorted(missing)))
        if unexpected:
            details.append("unexpected " + ", ".join(sorted(unexpected)))
        raise CalculationError("invalid_inputs", f"{entry.id}: {'. '.join(details)}.")

    recorded: dict[str, Quantity] = {}
    normalized: dict[str, Quantity] = {}
    used: dict[str, Constant] = {}
    assumptions = entry.assumptions
    for name, value in inputs.items():
        if isinstance(value, Constant):
            if constant(value.id) != value:
                raise CalculationError(
                    "invalid_inputs", f"Modified catalogue constant {value.id!r}."
                )
            used[value.id] = value
            quantity = value.quantity
        elif isinstance(value, Quantity):
            quantity = value
        else:
            raise CalculationError("invalid_inputs", f"{name} requires Quantity or Constant.")
        converted = normalize(fields[name], quantity)
        if name != "eccentricity" and converted.value <= 0:
            raise _outside(f"{name} must be positive.")
        normalized[name] = converted
        recorded[name] = Quantity(float(quantity.value), quantity.unit)

    if "central_body_radius" in fields and "central_body_radius" not in normalized:
        body = inputs.get("mu")
        if isinstance(body, Constant) and body.id == "earth_gm":
            surface = constant("earth_equatorial_radius")
            used[surface.id] = surface
            normalized["central_body_radius"] = surface.quantity
            assumptions += ("The WGS 84 equatorial radius is the reference surface.",)
        else:
            assumptions += ("The caller must confirm clearance from the central body.",)

    values = {name: quantity.value for name, quantity in normalized.items()}
    if entry.id == "rocket_equation":
        if ("exhaust_velocity" in values) == ("specific_impulse" in values):
            raise CalculationError(
                "invalid_inputs", "Supply exactly one of exhaust_velocity or specific_impulse."
            )
        if "specific_impulse" in values:
            gravity = constant("standard_gravity")
            used[gravity.id] = gravity
            values["exhaust_velocity"] = _positive_result(
                gravity.quantity.value * values["specific_impulse"]
            )

    try:
        computed = _SOLVERS[entry.id](values)
    except ArithmeticError as error:
        raise _range_error() from error
    if not all(math.isfinite(value) for value in computed.values()):
        raise _range_error()
    if computed.keys() != {field.id for field in entry.outputs}:
        raise RuntimeError(f"Formula outputs disagree with the registry for {entry.id}.")

    if verify:
        try:
            check = _result_check(entry.id, values, computed)
        except ArithmeticError:
            check = unverified("Result check", "The check exceeded numeric range.")
    else:
        check = unverified("Disabled by caller", "The result check was skipped.")
    status = entry.status
    if check.status != "passed" or status == "unverified":
        status = "unverified"
    elif check.kind == "consistency":
        status = "cross-checked"
    elif check.kind != "independent_numerical" or entry.evidence is None:
        status = "unverified"
    return ResultPassport(
        formula_id=entry.id,
        formula_version=entry.version,
        formula_name=entry.name,
        equation=entry.equation,
        formula_status=entry.status,
        status=status,
        inputs=MappingProxyType(recorded),
        normalized_inputs=MappingProxyType(normalized),
        outputs=MappingProxyType(
            {field.id: Quantity(computed[field.id], field.unit) for field in entry.outputs}
        ),
        assumptions=assumptions,
        applicability=entry.applicability,
        sources=entry.sources,
        constants=tuple(used.values()),
        verification=check,
        evidence=entry.evidence,
    )
