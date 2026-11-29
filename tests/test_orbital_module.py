from __future__ import annotations

import json
import math

import numpy as np
import pint
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from scipy.integrate import quad, solve_ivp
from scipy.optimize import brentq

from clovey import CalculationError, Quantity, _orbital, calculate, constant, formula, list_formulas

GM = constant("earth_gm")
EARTH_RADIUS = constant("earth_equatorial_radius")
G0 = constant("standard_gravity")
MU = GM.quantity.value
R = EARTH_RADIUS.quantity.value


def q(value: float, unit: str = "m") -> Quantity:
    return Quantity(value, unit)


def crossing(start: float, speed: float, *, full_orbit: bool = False):
    """Solve the Newtonian IVP in scaled coordinates, independently of production."""

    def dynamics(_time, xyv):
        xy = xyv[:2]
        return np.r_[xyv[2:], -xy / np.linalg.norm(xy) ** 3]

    def axis(_time, xyv):
        return xyv[1]

    # Initial y=0 is an upward crossing. The next upward one closes the orbit.
    axis.direction = 1 if full_orbit else -1
    axis.terminal = 2 if full_orbit else True
    result = solve_ivp(
        dynamics,
        (0, 30),
        [start, 0, 0, speed],
        method="DOP853",
        events=axis,
        rtol=2e-12,
        atol=2e-13,
        max_step=0.25,
    )
    assert result.status == 1
    return result.t_events[0][-1], result.y_events[0][-1]


def reference_arc(radius1: float, radius2: float, *, full_orbit: bool = False):
    """Find the velocity by shooting to the other apsis, using no vis-viva formula."""
    scale = max(radius1, radius2)
    start, end = radius1 / scale, radius2 / scale
    velocity_scale = math.sqrt(MU / scale)

    def miss(speed):
        _, state = crossing(start, speed)
        return -state[0] - end

    # Root bracket specified in units of the local circular-speed scale.
    bracket = (0.55 / math.sqrt(start), 1.3 / math.sqrt(start))
    trial = brentq(miss, *bracket, xtol=2e-13)
    duration, state = crossing(start, trial, full_orbit=full_orbit)
    return (
        trial * velocity_scale,
        np.linalg.norm(state[2:]) * velocity_scale,
        duration * scale / velocity_scale,
        np.linalg.norm(state[:2]) * scale,
    )


def test_registry_and_conventional_constants():
    units = pint.UnitRegistry()
    assert len(list_formulas()) == 6
    assert (GM.quantity, GM.year) == (q(398600435507000, "m**3/s**2"), 2021)
    assert "TDB" in GM.time_scale
    assert (EARTH_RADIUS.quantity, EARTH_RADIUS.year) == (q(6378137), 2014)
    assert (G0.quantity, G0.year) == (q(9.80665, "m/s**2"), 1901)
    for entry in list_formulas():
        assert entry.assumptions and entry.applicability and entry.outputs
        assert entry.status in {"verified", "cross-checked"}
        assert all(source.accessed for source in entry.sources)
        assert any(
            source.version_url and "bryanwweber" in source.version_url for source in entry.sources
        )
        for field in entry.inputs + entry.outputs:
            dimension = (
                units.Unit("").dimensionality
                if field.dimension == "dimensionless"
                else units.get_dimensionality(field.dimension)
            )
            assert units.Unit(field.unit).dimensionality == dimension
    for name in ("vis_viva", "hohmann_transfer"):
        assert any(
            source.kind == "print" and "Curtis" in source.author for source in formula(name).sources
        )


def test_rocket_against_mass_integral_and_specific_impulse():
    masses = {"initial_mass": q(12, "tonne"), "final_mass": q(4900, "kg")}
    impulse = q(310, "s")
    c = G0.quantity.value * impulse.value
    expected, _ = quad(lambda mass: c / mass, 4900, 12000, epsabs=1e-9)
    for key, value in (("exhaust_velocity", q(c, "m/s")), ("specific_impulse", impulse)):
        result = calculate("rocket_equation", **masses, **{key: value})
        assert result.outputs["delta_v"].value == pytest.approx(expected, rel=2e-11)
        assert result.verification.status == "passed"
        assert (G0 in result.constants) == (key == "specific_impulse")
    assert result.normalized_inputs["initial_mass"] == q(12000, "kg")


def test_circular_speed_against_periodic_shooting():
    radius = R + 500_000
    departure, _, _, _ = reference_arc(radius, radius)
    result = calculate("circular_speed", mu=GM, radius=q(radius / 1000, "km"))
    assert result.outputs["speed"].value == pytest.approx(departure, rel=2e-10)
    assert result.verification.status == "passed"
    assert result.inputs["radius"].unit == "km"
    assert GM in result.constants


def test_escape_against_work_to_infinity():
    # Integrate gravitational work in units of mu/r, using distance in units of r.
    work, _ = quad(lambda distance: distance**-2, 1, np.inf, epsabs=1e-12)
    result = calculate("escape_speed", mu=GM, radius=EARTH_RADIUS, central_body_radius=EARTH_RADIUS)
    assert result.outputs["speed"].value == pytest.approx(math.sqrt(2 * work * MU / R), rel=2e-11)
    assert result.verification.status == "passed"
    assert result.constants.count(EARTH_RADIUS) == 1


def test_vis_viva_against_integrated_speed_and_energy():
    periapsis = R + 450_000
    apoapsis = R + 3_000_000
    _, arrival_speed, _, arrival_radius = reference_arc(periapsis, apoapsis)
    result = calculate(
        "vis_viva", mu=GM, radius=q(apoapsis), semi_major_axis=q((periapsis + apoapsis) / 2)
    )
    assert result.outputs["speed"].value == pytest.approx(arrival_speed, rel=2e-10)
    energy = arrival_speed**2 / 2 - MU / arrival_radius
    assert result.outputs["specific_energy"].value == pytest.approx(energy, rel=2e-10)
    assert result.verification.status == "passed"
    assert "RK4" in result.verification.method
    assert result.status == "cross-checked"


def test_period_against_one_full_integrated_revolution():
    periapsis = R + 450_000
    apoapsis = R + 3_000_000
    _, _, duration, ending_radius = reference_arc(periapsis, apoapsis, full_orbit=True)
    a = (apoapsis + periapsis) / 2
    result = calculate(
        "orbital_period",
        mu=GM,
        semi_major_axis=q(a),
        eccentricity=q((apoapsis - periapsis) / (2 * a) * 100, "percent"),
    )
    assert result.outputs["period"].value == pytest.approx(duration, rel=2e-10)
    assert ending_radius == pytest.approx(periapsis, rel=2e-10)
    assert result.verification.status == "passed"


@pytest.mark.parametrize("outward", [True, False])
def test_hohmann_against_integrated_half_ellipse(outward):
    radii = (R + 500_000, R + 6_000_000)
    r1, r2 = radii if outward else radii[::-1]
    v1, v2, duration, ending_radius = reference_arc(r1, r2)
    _, _, orbit_period, _ = reference_arc(r1, r2, full_orbit=True)
    circle1, _, _, _ = reference_arc(r1, r1)
    circle2, _, _, _ = reference_arc(r2, r2)
    result = calculate("hohmann_transfer", mu=GM, departure_radius=q(r1), arrival_radius=q(r2))
    expected = {
        "departure_delta_v": v1 - circle1,
        "arrival_delta_v": circle2 - v2,
        "total_delta_v": abs(v1 - circle1) + abs(circle2 - v2),
        "transfer_time": duration,
    }
    for name, value in expected.items():
        assert result.outputs[name].value == pytest.approx(value, rel=3e-10)
    assert duration == pytest.approx(orbit_period / 2, rel=3e-10)
    assert ending_radius == pytest.approx(r2, rel=2e-10)
    assert result.verification.status == "passed"
    assert {"arrival_radius", "transfer_time"} <= {x.name for x in result.verification.comparisons}
    passport = json.loads(json.dumps(result.to_dict(), allow_nan=False))
    assert passport["formula_id"] == "hohmann_transfer"
    assert passport["status"] == "cross-checked"
    assert passport["assumptions"] and passport["applicability"]
    assert passport["sources"][0]["accessed"] == "2026-11-28"
    assert passport["constants"][0]["time_scale"] == GM.time_scale


def test_equal_masses_and_equal_radii():
    still = calculate(
        "rocket_equation",
        initial_mass=q(2, "kg"),
        final_mass=q(2, "kg"),
        exhaust_velocity=q(1, "km/s"),
    )
    assert still.outputs["delta_v"].value == 0
    radius = q(R + 500_000)
    same = calculate("hohmann_transfer", mu=GM, departure_radius=radius, arrival_radius=radius)
    assert all(value.value == 0 for value in same.outputs.values())


@pytest.mark.parametrize(
    ("name", "inputs", "code"),
    [
        ("circular_speed", {"radius": q(2, "s")}, "dimension_mismatch"),
        ("circular_speed", {"radius": q(-1)}, "outside_applicability"),
        ("escape_speed", {"radius": q(float("nan"))}, "invalid_inputs"),
        ("escape_speed", {"radius": q(2, "kg")}, "dimension_mismatch"),
        (
            "escape_speed",
            {"radius": q(R - 1), "central_body_radius": EARTH_RADIUS},
            "outside_applicability",
        ),
        ("vis_viva", {"radius": q(2e7), "semi_major_axis": q(1e7)}, "outside_applicability"),
        (
            "orbital_period",
            {"semi_major_axis": q(1e7), "eccentricity": q(1.1, "dimensionless")},
            "outside_applicability",
        ),
        (
            "orbital_period",
            {"semi_major_axis": q(1e7), "eccentricity": q(1, "degree")},
            "dimension_mismatch",
        ),
        (
            "hohmann_transfer",
            {"departure_radius": q(1e7), "arrival_radius": q(0)},
            "outside_applicability",
        ),
        (
            "rocket_equation",
            {"initial_mass": q(2, "kg"), "final_mass": q(3, "kg"), "exhaust_velocity": q(5, "m/s")},
            "outside_applicability",
        ),
        (
            "rocket_equation",
            {"initial_mass": q(2, "kg"), "final_mass": q(1, "kg"), "exhaust_velocity": q(2)},
            "dimension_mismatch",
        ),
    ],
)
def test_invalid_input_has_actionable_error(name, inputs, code):
    arguments = inputs if name == "rocket_equation" else {"mu": GM, **inputs}
    with pytest.raises(CalculationError) as raised:
        calculate(name, **arguments)
    assert raised.value.code == code
    assert raised.value.message


@pytest.mark.parametrize(
    ("name", "overrides"),
    [
        ("rocket_equation", {"initial_mass": q(4, "m"), "final_mass": q(2, "kg")}),
        ("circular_speed", {"radius": q(7000, "kg")}),
        ("escape_speed", {"radius": q(7000, "s")}),
        ("vis_viva", {"radius": q(7000, "km"), "semi_major_axis": q(7000, "kg")}),
        ("orbital_period", {"semi_major_axis": q(7000, "s"), "eccentricity": q(0, "1")}),
        ("hohmann_transfer", {"departure_radius": q(7000, "km"), "arrival_radius": q(9000, "s")}),
    ],
)
def test_every_formula_rejects_wrong_dimensions(name, overrides):
    base = {} if name == "rocket_equation" else {"mu": GM}
    with pytest.raises(CalculationError) as raised:
        calculate(name, **base, **overrides)
    assert raised.value.code == "dimension_mismatch"


@settings(max_examples=30, deadline=None)
@given(st.floats(min_value=7e6, max_value=1e10), st.floats(min_value=1.01, max_value=100))
def test_orbital_scaling_properties(radius, multiple):
    def output(name, key, **inputs):
        return calculate(name, verify=False, mu=GM, **inputs).outputs[key].value

    speed = output("circular_speed", "speed", radius=q(radius))
    assert output("circular_speed", "speed", radius=q(radius * multiple)) == pytest.approx(
        speed / math.sqrt(multiple), rel=2e-14
    )
    assert output("escape_speed", "speed", radius=q(radius)) > speed
    assert output("vis_viva", "speed", radius=q(radius), semi_major_axis=q(radius)) == speed
    a = {"semi_major_axis": q(radius), "eccentricity": q(0, "dimensionless")}
    first = output("orbital_period", "period", **a)
    a["semi_major_axis"] = q(radius * multiple)
    assert output("orbital_period", "period", **a) == pytest.approx(
        first * multiple**1.5, rel=2e-14
    )
    asc = calculate(
        "hohmann_transfer",
        verify=False,
        mu=GM,
        departure_radius=q(radius),
        arrival_radius=q(radius * multiple),
    )
    desc = calculate(
        "hohmann_transfer",
        verify=False,
        mu=GM,
        arrival_radius=q(radius),
        departure_radius=q(radius * multiple),
    )
    assert asc.outputs["total_delta_v"] == desc.outputs["total_delta_v"]
    assert asc.outputs["departure_delta_v"].value == -desc.outputs["arrival_delta_v"].value


@settings(max_examples=30, deadline=None)
@given(st.floats(min_value=1, max_value=1e5), st.floats(min_value=1.01, max_value=1000))
def test_rocket_mass_scale_invariance(mass, ratio):
    def increment(scale):
        return (
            calculate(
                "rocket_equation",
                verify=False,
                initial_mass=q(mass * ratio * scale, "kg"),
                final_mass=q(mass * scale, "kg"),
                specific_impulse=q(300, "s"),
            )
            .outputs["delta_v"]
            .value
        )

    assert increment(10) == pytest.approx(increment(1), rel=2e-14)


def test_unverified_when_check_skipped_or_orbit_requires_more_steps():
    skipped = calculate("circular_speed", verify=False, mu=GM, radius=q(R + 800_000))
    assert skipped.verification.status == "unverified"
    extreme = calculate(
        "orbital_period", mu=GM, semi_major_axis=q(1e9), eccentricity=q(0.99, "dimensionless")
    )
    assert extreme.outputs["period"].value > 0
    assert extreme.verification.status == "unverified"


def test_failed_check_never_becomes_a_verified_passport(monkeypatch):
    monkeypatch.setitem(_orbital._SOLVERS, "circular_speed", lambda _values: {"speed": 10.0})
    invalid = calculate("circular_speed", mu=GM, radius=q(R + 500_000))
    assert invalid.verification.status == "failed"
    assert invalid.status == "unverified"


def test_reference_surface_rejects_orbits_that_intersect_it():
    with pytest.raises(CalculationError, match="reference surface"):
        calculate("orbital_period", mu=GM, semi_major_axis=q(R + 1000), eccentricity=q(0.01, "1"))
    result = calculate("circular_speed", mu=GM, radius=q(R + 500_000))
    assert result.normalized_inputs["central_body_radius"] == EARTH_RADIUS.quantity
    assert any("WGS 84" in assumption for assumption in result.assumptions)


def test_close_transfer_keeps_nonzero_impulses():
    start = R + 500_000
    end = math.nextafter(start, math.inf)
    result = calculate("hohmann_transfer", mu=GM, departure_radius=q(start), arrival_radius=q(end))
    assert result.outputs["departure_delta_v"].value > 0
    assert result.outputs["arrival_delta_v"].value > 0
