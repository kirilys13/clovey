"""Published worked examples and Earth reference values.

Absolute tolerances are in the SI units of the calculator outputs. The Earth
cases use the catalogue DE440 GM and WGS 84 radius. Printed inputs and answers
are rounded, and the coarse geophysical references use different conventions.
"""

import pytest

from clovey import Quantity, calculate, constant

GM = constant("earth_gm")
RADIUS = constant("earth_equatorial_radius")


def test_rocket_openstax_worked_example():
    # OpenStax, College Physics, §8.7 after Eq. 8.80, Eqs. 8.81–8.82.
    # https://openstax.org/books/college-physics/pages/8-7-introduction-to-rocket-propulsion
    # The book solves for mass ratio. Its rounded 88:1 is used in the forward direction.
    result = calculate(
        "rocket_equation",
        initial_mass=Quantity(88, "kg"),
        final_mass=Quantity(1, "kg"),
        exhaust_velocity=Quantity(2.5, "km/s"),
    )
    assert result.outputs["delta_v"].value == pytest.approx(11_200, abs=15)


@pytest.mark.parametrize("radius, expected", [(42164, 3075), (7000, 7546)])
def test_circular_speed_curtis_worked_examples(radius, expected):
    # Curtis, 1st ed., Example 2.3 pp. 53–54, and Example 6.3 p. 265, part (a).
    # https://www.hlevkin.com/hlevkin/90MathPhysBioBooks/Mechanics/Curtis_OrbitamMechForEngineeringStudents.pdf
    result = calculate("circular_speed", mu=GM, radius=Quantity(radius, "km"))
    assert result.outputs["speed"].value == pytest.approx(expected, abs=0.6)


def test_escape_openstax_worked_example():
    # OpenStax, University Physics Vol. 1, §13.3, Example 13.7, Earth part.
    # https://openstax.org/books/university-physics-volume-1/pages/13-3-gravitational-potential-energy-and-total-energy
    result = calculate("escape_speed", mu=GM, radius=RADIUS)
    assert result.outputs["speed"].value == pytest.approx(11_200, abs=50)


@pytest.mark.parametrize("radius, expected", [(6778, 9700), (27110, 2425)])
def test_vis_viva_curtis_worked_example(radius, expected):
    # Curtis, 1st ed., Example 2.5 pp. 61–62, answers (a), (c), and (e).
    # https://www.hlevkin.com/hlevkin/90MathPhysBioBooks/Mechanics/Curtis_OrbitamMechForEngineeringStudents.pdf
    result = calculate(
        "vis_viva", mu=GM, radius=Quantity(radius, "km"), semi_major_axis=Quantity(16940, "km")
    )
    # Allow for independent rounding of a, r and the speeds in the printed solution.
    assert result.outputs["speed"].value == pytest.approx(expected, abs=2)


def test_orbital_period_curtis_worked_example():
    # Curtis, 1st ed., Example 2.5 pp. 61–62, answers (c) and (f).
    # https://www.hlevkin.com/hlevkin/90MathPhysBioBooks/Mechanics/Curtis_OrbitamMechForEngineeringStudents.pdf
    result = calculate(
        "orbital_period",
        mu=GM,
        semi_major_axis=Quantity(16940, "km"),
        eccentricity=Quantity(0.6, "dimensionless"),
    )
    assert result.outputs["period"].value == pytest.approx(21_950, abs=10)


def test_hohmann_curtis_worked_example():
    # Curtis, 1st ed., Example 6.3 pp. 265–268, ordinary transfer, parts (k)–(l).
    # https://www.hlevkin.com/hlevkin/90MathPhysBioBooks/Mechanics/Curtis_OrbitamMechForEngineeringStudents.pdf
    result = calculate(
        "hohmann_transfer",
        mu=GM,
        departure_radius=Quantity(7000, "km"),
        arrival_radius=Quantity(105000, "km"),
    )
    assert result.outputs["departure_delta_v"].value == pytest.approx(2786.8, abs=0.6)
    assert result.outputs["arrival_delta_v"].value == pytest.approx(1259.5, abs=0.6)
    assert result.outputs["total_delta_v"].value == pytest.approx(4046.3, abs=0.6)
    assert result.outputs["transfer_time"].value == pytest.approx(65_942, abs=2)


def test_geostationary_radius_and_sidereal_day():
    # ESA Bulletin 119 (August 2004), The Geostationary Orbit: radius 42,164 km.
    # https://www.esa.int/esapub/bulletin/bulletin119/bul119_chap8.pdf
    # USNO, Sidereal Time, Notes: approximately 23 h 56 min 4 s.
    # https://aa.usno.navy.mil/data/siderealtime
    def period(radius_km):
        result = calculate(
            "orbital_period",
            mu=GM,
            semi_major_axis=Quantity(radius_km, "km"),
            eccentricity=Quantity(0, "dimensionless"),
        )
        return result.outputs["period"].value

    day = 23 * 3600 + 56 * 60 + 4
    assert period(42164) == pytest.approx(day, abs=1)
    # The period increases with radius, so this brackets the radius for the published day.
    assert period(42163) < day < period(42165)


def test_earth_surface_escape_speed_nasa_fact_sheet():
    # NASA NSSDC Earth Fact Sheet, Bulk parameters, Escape velocity (km/s).
    # https://nssdc.gsfc.nasa.gov/planetary/factsheet/earthfact.html
    # Allow 10 m/s for different reference radii and rounding in the fact sheet.
    result = calculate("escape_speed", mu=GM, radius=RADIUS)
    assert result.outputs["speed"].value == pytest.approx(11_186, abs=10)


def test_low_orbit_period_nasa_station_fact_sheet():
    # NASA Earth Observatory, Human Spaceflight Factsheet, Orbit at about 400 km.
    # https://science.nasa.gov/earth/earth-observatory/human-spaceflight-factsheet/
    # Use the published 91–93 minute range for the Station, not a fixed ephemeris.
    result = calculate(
        "orbital_period",
        mu=GM,
        semi_major_axis=Quantity(RADIUS.quantity.value + 400_000, "m"),
        eccentricity=Quantity(0, "dimensionless"),
    )
    assert 91 * 60 <= result.outputs["period"].value <= 93 * 60
