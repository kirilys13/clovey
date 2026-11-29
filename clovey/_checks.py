"""Consistency checks and numerical integrations used by result passports."""

from __future__ import annotations

import math
from collections.abc import Callable
from typing import cast

from ._model import CheckKind, Comparison, Verification

_ORBIT_METHOD = "Newtonian two-body RK4 with step refinement and axis crossings"
_TOLERANCE = 2e-6
State = tuple[float, float, float, float]


def unverified(method: str, detail: str, *, kind: CheckKind = "not_performed") -> Verification:
    return Verification("unverified", method, detail, kind=kind)


def _comparison(
    name: str, calculated: float, reference: float, unit: str, scale: float
) -> Comparison:
    if not all(math.isfinite(value) for value in (calculated, reference, scale)):
        raise ArithmeticError("Verification exceeded numeric range.")
    tolerance = max(_TOLERANCE * abs(scale), math.ulp(calculated))
    return Comparison(name, calculated, reference, tolerance, unit)


def _report(
    method: str, detail: str, *comparisons: Comparison, kind: CheckKind = "independent_numerical"
) -> Verification:
    passed = all(abs(item.calculated - item.reference) <= item.tolerance for item in comparisons)
    return Verification("passed" if passed else "failed", method, detail, comparisons, kind)


def _simpson(function: Callable[[float], float], end: float, steps: int) -> float:
    step = end / steps
    weighted = math.fsum(
        (4 if index % 2 else 2) * function(index * step) for index in range(1, steps)
    )
    return (function(0.0) + weighted + function(end)) * step / 3


def rocket_check(initial: float, final: float, exhaust: float, delta_v: float) -> Verification:
    method = "Composite Simpson integration of acceleration versus retained mass"
    loss = (initial - final) / initial
    if loss == 1:
        return unverified(
            method,
            "The final mass is below the quadrature's normalized resolution.",
            kind="independent_numerical",
        )

    def impulse(fraction: float) -> float:
        return loss / (1 - loss * fraction)

    coarse = _simpson(impulse, 1, 128)
    fine = _simpson(impulse, 1, 512)
    if abs(coarse - fine) > 5e-7 * abs(fine):
        return unverified(
            method,
            "The mass integral did not converge within the check budget.",
            kind="independent_numerical",
        )
    reference = exhaust * fine
    return _report(
        method,
        "Integrated the momentum balance from initial to final mass.",
        _comparison("delta_v", delta_v, reference, "m/s", reference),
    )


def circular_check(mu: float, radius: float, speed: float) -> Verification:
    method = "Radial Newtonian force balance"
    # Check a dimensionless ratio so squared speeds and accelerations stay finite.
    ratio = (speed / math.sqrt(mu / radius)) ** 2
    return _report(
        method,
        "Centripetal acceleration divided by gravitational acceleration.",
        _comparison("acceleration_ratio", ratio, 1.0, "dimensionless", 1.0),
        kind="consistency",
    )


def escape_check(mu: float, radius: float, speed: float) -> Verification:
    method = "Composite Simpson integration of gravitational work to infinity"

    def compact_work(angle: float) -> float:
        # Substitute distance/r = 1 + tan(angle) in the work integral.
        return 1 / (math.cos(angle) + math.sin(angle)) ** 2

    integral = _simpson(compact_work, math.pi / 2, 128)
    reference = math.sqrt(mu) / math.sqrt(radius) * math.sqrt(2 * integral)
    return _report(
        method,
        "Equated the integrated gravitational work per unit mass to initial kinetic energy.",
        _comparison("speed", speed, reference, "m/s", reference),
    )


def _derivative(state: State) -> State:
    x, y, vx, vy = state
    r = math.hypot(x, y)
    inverse_cube = (1 / r) ** 3
    return vx, vy, -x * inverse_cube, -y * inverse_cube


def _advance(state: State, rate: State, step: float) -> State:
    return cast(State, tuple(value + step * slope for value, slope in zip(state, rate)))


def _rk4(state: State, step: float) -> State:
    first = _derivative(state)
    second = _derivative(_advance(state, first, step / 2))
    third = _derivative(_advance(state, second, step / 2))
    fourth = _derivative(_advance(state, third, step))
    return cast(
        State,
        tuple(
            value + step * (a + 2 * b + 2 * c + d) / 6
            for value, a, b, c, d in zip(state, first, second, third, fourth)
        ),
    )


def _axis_event(before: State, step: float) -> tuple[float, State]:
    left, right = 0.0, step
    for _ in range(22):
        middle = (left + right) / 2
        at_middle = _rk4(before, middle)
        if (before[1] > 0) == (at_middle[1] > 0):
            left = middle
        else:
            right = middle
    elapsed = (left + right) / 2
    return elapsed, _rk4(before, elapsed)


def _trajectory(
    initial: State, steps_per_time_unit: int, full_turn: bool
) -> tuple[float, State] | None:
    step = 1 / steps_per_time_unit
    state = initial
    crossed_opposite_axis = False
    for index in range(14 * steps_per_time_unit):
        next_state = _rk4(state, step)
        if state[1] > 0 >= next_state[1]:
            if not full_turn:
                part, at_crossing = _axis_event(state, step)
                return index * step + part, at_crossing
            crossed_opposite_axis = True
        elif full_turn and crossed_opposite_axis and state[1] < 0 <= next_state[1]:
            part, at_crossing = _axis_event(state, step)
            return index * step + part, at_crossing
        state = next_state
    return None


def _arc(
    start_radius: float, eccentricity: float, *, full_turn: bool = False
) -> tuple[float, float, State] | None:
    # Units: a, sqrt(mu/a), and a/sqrt(mu/a). Start tangentially at an apsis
    # using h^2 = mu*a*(1-e^2), independently of the production speed formula.
    if eccentricity > 0.85:
        return None
    initial_speed = math.sqrt((1 - eccentricity) * (1 + eccentricity)) / start_radius
    initial = (start_radius, 0.0, 0.0, initial_speed)
    previous = None
    for density in (128, 256, 512, 1024):
        result = _trajectory(initial, density, full_turn)
        if result is None:
            return None
        if previous is not None:
            time, state = result
            old_time, old_state = previous
            time_converged = abs(time - old_time) <= 1e-7 * max(1, abs(time))
            state_converged = all(
                abs(a - b) <= 1e-7 * max(1, abs(a)) for a, b in zip(state, old_state)
            )
            if time_converged and state_converged:
                return time, initial_speed, state
        previous = result
    return None


def _arc_unverified() -> Verification:
    return unverified(
        _ORBIT_METHOD,
        "Orbit check requires eccentricity at most 0.85 and convergent step refinement.",
        kind="independent_numerical",
    )


def period_check(mu: float, a: float, e: float, period: float) -> Verification:
    arc = _arc(1 - e, e, full_turn=True)
    if arc is None:
        return _arc_unverified()
    time, initial_speed, (x, y, vx, vy) = arc
    time_scale = a / (math.sqrt(mu) / math.sqrt(a))
    return _report(
        _ORBIT_METHOD,
        "The next upward crossing returns to the starting apsis after one revolution.",
        _comparison("period", period, time * time_scale, "s", time_scale),
        _comparison("closure_position", 0, math.hypot(x - (1 - e), y) * a, "m", a),
        _comparison("closure_velocity", 0, math.hypot(vx, vy - initial_speed), "dimensionless", 1),
    )


def vis_viva_check(mu: float, a: float, radius: float, speed: float, energy: float) -> Verification:
    target = radius / a
    arc = _arc(2 - target, abs(1 - target))
    if arc is None:
        return _arc_unverified()
    _, _, (x, y, vx, vy) = arc
    arrival_radius = math.hypot(x, y)
    arrival_speed = math.hypot(vx, vy)
    speed_scale = math.sqrt(mu) / math.sqrt(a)
    energy_scale = speed_scale * speed_scale
    arrival_energy = (arrival_speed**2 / 2 - 1 / arrival_radius) * energy_scale
    return _report(
        _ORBIT_METHOD,
        "Integrated from the opposite apsis and measured speed and energy at arrival.",
        _comparison("arrival_radius", radius, arrival_radius * a, "m", a),
        _comparison("speed", speed, arrival_speed * speed_scale, "m/s", speed_scale),
        _comparison("specific_energy", energy, arrival_energy, "m**2/s**2", energy_scale),
    )


def transfer_check(
    mu: float, a: float, r1: float, r2: float, results: dict[str, float]
) -> Verification:
    if r1 == r2:
        return _report(
            "Equal-orbit boundary",
            "Coincident circular orbits require no impulses or coast.",
            *(
                _comparison(key, value, 0, "s" if key == "transfer_time" else "m/s", 0)
                for key, value in results.items()
            ),
            kind="consistency",
        )
    departure, target = r1 / a, r2 / a
    arc = _arc(departure, abs(1 - departure))
    if arc is None:
        return _arc_unverified()
    time, initial_speed, (x, y, vx, vy) = arc
    speed_scale = math.sqrt(mu) / math.sqrt(a)
    time_scale = a / speed_scale
    d1 = (initial_speed - 1 / math.sqrt(departure)) * speed_scale
    d2 = (1 / math.sqrt(target) - math.hypot(vx, vy)) * speed_scale
    return _report(
        _ORBIT_METHOD,
        "Measured the opposite-axis arrival and compared arrival radius, coast time and impulses.",
        _comparison("arrival_radius", r2, math.hypot(x, y) * a, "m", a),
        _comparison("transfer_time", results["transfer_time"], time * time_scale, "s", time_scale),
        _comparison("departure_delta_v", results["departure_delta_v"], d1, "m/s", speed_scale),
        _comparison("arrival_delta_v", results["arrival_delta_v"], d2, "m/s", speed_scale),
        _comparison(
            "total_delta_v", results["total_delta_v"], abs(d1) + abs(d2), "m/s", speed_scale
        ),
    )
