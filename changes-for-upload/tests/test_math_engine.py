from __future__ import annotations

import pytest

import stage1_math_engine as engine
from conftest import model, variable
from stage1_math_engine import ModelError, solve_model


@pytest.mark.parametrize("root", range(-9, 9))
def test_exact_linear_models(root: int) -> None:
    # These synthetic equations are constructed from the expected root by hand.
    # Dividing both sides after adding 5 gives x = root.
    data = model([variable("x")], [("3*x-5", str(3 * root - 5))], "x")
    result = solve_model(data)
    assert result["status"] == "solved"
    assert result["solutions"] == [str(root)]
    assert result["checks"]["witnesses"] == [
        {
            "values": {"x": str(root)},
            "equation_residuals": ["0"],
            "conservation_residuals": [],
        }
    ]


@pytest.mark.parametrize("factor", range(1, 9))
def test_exact_factored_quadratics(factor: int) -> None:
    data = model([variable("x")], [(f"(x+{factor})*(x-{factor + 1})", "0")], "x")
    assert solve_model(data)["solutions"] == [str(-factor), str(factor + 1)]


@pytest.mark.parametrize(("x", "y"), [(1, 2), (-2, 4), (0, -3), (5, 0), (-4, -2), (0, 0)])
def test_exact_linear_systems(x: int, y: int) -> None:
    # Adding and subtracting these equations gives 2*x and 2*y respectively.
    data = model([variable("x"), variable("y")], [("x+y", str(x + y)), ("x-y", str(x - y))], "x")
    checked = solve_model(data)["checks"]["witnesses"]
    assert checked == [
        {
            "values": {"x": str(x), "y": str(y)},
            "equation_residuals": ["0", "0"],
            "conservation_residuals": [],
        }
    ]


@pytest.mark.parametrize(
    ("lhs", "rhs", "expected"),
    [
        ("x**2", "4", "2"),
        ("(x-1)**2", "0", "1"),
        ("2*x", "3", "3/2"),
        ("x", ".5 + 1. + 2e-1", "17/10"),
        ("x", "2**-1", "1/2"),
        ("x", "(-2)**0", "1"),
        ("(x-2)**4", "(x-2)**4+x-2", "2"),
        ("x", "(2+I)/(1+I)", "3/2 - I/2"),
        ("x**2", "-1", "-I"),
        ("x", "(x-x)**2", "0"),
    ],
)
def test_exact_special_cases(lhs: str, rhs: str, expected: str) -> None:
    domain = "complex" if "I" in expected else "nonnegative"
    result = solve_model(model([variable("x", domain=domain)], [(lhs, rhs)], "x"))
    assert expected in result["solutions"]
    if lhs != "x**2" or rhs != "-1":
        assert result["solutions"] == [expected]
    else:
        assert result["solutions"] == ["-I", "I"]


def test_dimensions_and_conservation() -> None:
    # Synthetic unit identity: dividing a length of 6 m by a speed of 2 m/s gives 3 s.
    data = model(
        [
            variable("t", "s"),
            variable("d", "m", value="6"),
            variable("v", "m/s", value="2"),
        ],
        [("t", "d/v")],
        "t",
        (("v*t", "d"),),
    )
    result = solve_model(data)
    assert result["solutions"] == ["3"]
    assert result["unit"] == "s"
    assert result["checks"]["dimensions"] is True
    assert result["checks"]["witnesses"][0]["conservation_residuals"] == ["0"]
    data["conservation"][0]["rhs"] = "d+d"
    with pytest.raises(ModelError, match="^conservation_failed:"):
        solve_model(data)
    data["equations"][0]["rhs"] = "d"
    with pytest.raises(ModelError, match="^dimension_mismatch:"):
        solve_model(data)


@pytest.mark.parametrize("denominator", ["0", "x-x", "z", "I*I+1"])
def test_zero_denominator_is_undefined(denominator: str) -> None:
    data = model([variable("x"), variable("z", value="0")], [("x", f"1/({denominator})")], "x")
    with pytest.raises(ModelError, match="^undefined_expression:"):
        solve_model(data)


@pytest.mark.parametrize("base", ["0", "x-x", "z"])
@pytest.mark.parametrize("exponent", ["0", "-1"])
def test_nonpositive_power_of_zero_is_undefined(base: str, exponent: str) -> None:
    data = model([variable("x"), variable("z", value="0")], [("x", f"({base})**{exponent}")], "x")
    with pytest.raises(ModelError, match="^undefined_expression:"):
        solve_model(data)


@pytest.mark.parametrize(
    ("equations", "code"),
    [
        ([("x", "x**0")], "unsupported_model"),
        ([("x", "1/x")], "unsupported_model"),
        ([("x", "x")], "underdetermined"),
        ([("x", "x"), ("1", "2")], "contradiction"),
        ([("x", "2"), ("x", "3")], "contradiction"),
        ([("x**3", "1")], "unsupported_model"),
        ([("x**4*x", "1")], "unsupported_model"),
        ([("x", "undeclared")], "unknown_variable"),
        ([("x", "1e13")], "invalid_number"),
        ([("x", "(1,2)")], "schema_error"),
        ([("x", "x(2)")], "expression_syntax"),
    ],
)
def test_expected_diagnostics(equations: list[tuple[str, str]], code: str) -> None:
    with pytest.raises(ModelError, match=f"^{code}:"):
        solve_model(model([variable("x")], equations, "x"))


def test_zero_equations_do_not_affect_candidates() -> None:
    data = model([variable("x")], [("x-x", "0"), ("x", "3")], "x")
    assert solve_model(data)["solutions"] == ["3"]
    data = model([variable("z", value="0")], [("z", "0")], "z")
    assert solve_model(data)["solutions"] == ["0"]


def test_expression_with_padding_can_reach_the_schema_limit() -> None:
    data = model([variable("x")], [("x", "2".ljust(240))], "x")
    assert solve_model(data)["solutions"] == ["2"]


def test_expression_parser_uses_schema_alphabet(simple_model: dict) -> None:
    invalid = "x\t+1"
    simple_model["equations"][0]["lhs"] = invalid
    with pytest.raises(ModelError, match="^schema_error:"):
        solve_model(simple_model)
    with pytest.raises(ModelError, match="^expression_syntax:"):
        engine._Expressions(simple_model["variables"]).parse(invalid)


def test_deep_invalid_model_is_reported_as_schema_error(simple_model: dict) -> None:
    nested = []
    for _ in range(2_000):
        nested = [nested]
    simple_model["equations"][0]["lhs"] = nested
    with pytest.raises(ModelError, match="^schema_error:"):
        solve_model(simple_model)


def test_recursive_schema_diagnostic_is_reported_as_schema_error(simple_model: dict) -> None:
    class RecursiveValue:
        def __repr__(self) -> str:
            return repr(self)

    simple_model["equations"][0]["lhs"] = RecursiveValue()
    with pytest.raises(ModelError, match=r"^schema_error: \$: Model exceeds .* depth\.$"):
        solve_model(simple_model)


def test_solver_dependency_failure_is_reported_as_unverified(
    simple_model: dict, monkeypatch
) -> None:
    def unavailable(*args, **kwargs) -> None:
        raise RuntimeError("simulated symbolic solver failure")

    monkeypatch.setattr(engine.sp, "roots", unavailable)
    with pytest.raises(ModelError, match="^unverified:") as error:
        solve_model(simple_model)
    assert isinstance(error.value.__cause__, RuntimeError)
