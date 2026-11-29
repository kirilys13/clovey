"""Exact SI polynomial models and uniformly sampled complex128 signals."""

from __future__ import annotations

import ast
import keyword
import math
from dataclasses import dataclass
from typing import cast

import numpy as np
import sympy as sp

from model_schema import validate_structure
from model_syntax import DECIMAL_LIMIT, EXPRESSION_TEXT, NUMBER_LITERAL


class ModelError(ValueError):
    """A model diagnosis suitable for feeding back to the translator."""

    def __init__(self, code: str, details: str) -> None:
        self.code = code
        self.details = details
        super().__init__(f"{code}: {details}")


# Exponents of mass, length and time, in that order. All magnitudes are SI.
Dimension = tuple[int, int, int]
SCALAR: Dimension = (0, 0, 0)
DIMENSIONS: dict[str, Dimension] = {
    "1": SCALAR,
    "rad": SCALAR,
    "kg": (1, 0, 0),
    "m": (0, 1, 0),
    "s": (0, 0, 1),
    "m/s": (0, 1, -1),
    "m/s^2": (0, 1, -2),
    "J": (1, 2, -2),
    "N": (1, 1, -2),
    "Hz": (0, 0, -1),
}
_MAX_DEGREE = 4
_MAX_BITS = 512


def _number(text: str) -> sp.Rational:
    match = NUMBER_LITERAL.fullmatch(text)
    if not match or len(text) > DECIMAL_LIMIT or abs(int(match.group(1) or 0)) > 12:
        raise ModelError("invalid_number", f"Unsupported decimal literal {text!r}.")
    return sp.Rational(text)


def _in_domain(value: sp.Expr, domain: str) -> bool:
    attribute = {
        "complex": "is_finite",
        "real": "is_real",
        "positive": "is_positive",
        "nonnegative": "is_nonnegative",
    }[domain]
    predicate = getattr(value, attribute)
    if predicate is None:
        raise ModelError("unverified", f"Cannot prove that {value} belongs to {domain}.")
    return bool(predicate)


@dataclass(frozen=True)
class _Quantity:
    poly: sp.Poly
    dimension: Dimension
    bare_zero: bool = False


def _common_dimension(left: _Quantity, right: _Quantity) -> Dimension:
    # A literal zero can be used in e.g. "v = 0". A declared 0 s still has units.
    if left.bare_zero:
        return right.dimension
    if right.bare_zero or left.dimension == right.dimension:
        return left.dimension
    raise ModelError(
        "dimension_mismatch",
        f"Incompatible (kg,m,s) exponents {left.dimension} and {right.dimension}.",
    )


def _bounded(poly: sp.Poly) -> sp.Poly:
    # Applied after each operation so a nested power cannot grow unchecked.
    for coefficient in poly.coeffs():
        for part in coefficient.as_real_imag():
            if max(int(part.p).bit_length(), int(part.q).bit_length()) > _MAX_BITS:
                raise ModelError("limit_exceeded", "Coefficient exceeds 512 bits.")
    return poly


class _Expressions:
    def __init__(self, variables: list[dict]) -> None:
        self.names: dict[str, _Quantity] = {}
        self.unknowns = tuple(sp.Symbol(v["name"]) for v in variables if v["value"] is None)
        self.generators = self.unknowns or (sp.Dummy("constant"),)
        for variable in variables:
            name = variable["name"]
            if name == "I" or keyword.iskeyword(name):
                raise ModelError("invalid_variable", f"Reserved variable {name!r}.")
            if variable["value"] is None:
                value = sp.Symbol(name)
            else:
                value = _number(variable["value"])
                if not _in_domain(value, variable["domain"]):
                    raise ModelError(
                        "contradiction",
                        f"Given {name}={value} violates domain {variable['domain']}.",
                    )
            self.names[name] = _Quantity(self._poly(value), DIMENSIONS[variable["unit"]])

    def _poly(self, value: sp.Expr) -> sp.Poly:
        return sp.Poly(value, *self.generators, domain=sp.QQ_I)

    def parse(self, text: str) -> _Quantity:
        if not EXPRESSION_TEXT.fullmatch(text):
            raise ModelError(
                "expression_syntax", "Expected a polynomial expression using ** for powers."
            )
        text = text.strip(" ")
        try:
            node = ast.parse(text, mode="eval").body
        except (SyntaxError, ValueError, RecursionError) as exc:
            raise ModelError("expression_syntax", f"Invalid expression {text!r}.") from exc
        if sum(1 for _ in ast.walk(node)) > 96:
            raise ModelError("limit_exceeded", "Expression exceeds 96 AST nodes.")
        return self._read(node, text)

    def _read(self, node: ast.AST, source: str) -> _Quantity:
        if isinstance(node, ast.Name):
            if node.id == "I":
                return _Quantity(self._poly(sp.I), SCALAR)
            if node.id not in self.names:
                raise ModelError("unknown_variable", f"Undeclared variable {node.id!r}.")
            return self.names[node.id]
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            # Read original digits, never an AST binary float.
            value = _number(ast.get_source_segment(source, node) or "")
            return _Quantity(self._poly(value), SCALAR, value == 0)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            q = self._read(node.operand, source)
            return (
                _Quantity(-q.poly, q.dimension, q.bare_zero) if isinstance(node.op, ast.USub) else q
            )
        if not isinstance(node, ast.BinOp):
            raise ModelError(
                "expression_syntax", "Only numbers, variable names and arithmetic are allowed."
            )
        left = self._read(node.left, source)
        if isinstance(node.op, ast.Pow):
            return self._power(left, node.right)
        right = self._read(node.right, source)
        if isinstance(node.op, (ast.Add, ast.Sub)):
            dimension = _common_dimension(left, right)
            poly = (
                left.poly + right.poly if isinstance(node.op, ast.Add) else left.poly - right.poly
            )
            return _Quantity(_bounded(poly), dimension)
        if isinstance(node.op, ast.Mult):
            if left.poly.total_degree() + right.poly.total_degree() > _MAX_DEGREE:
                raise ModelError(
                    "unsupported_model", "Intermediate polynomial degree exceeds four."
                )
            dim = cast(Dimension, tuple(a + b for a, b in zip(left.dimension, right.dimension)))
            return _Quantity(_bounded(left.poly * right.poly), dim)
        if isinstance(node.op, ast.Div):
            if right.poly.total_degree() != 0:
                raise ModelError("unsupported_model", "Variable denominators are unsupported.")
            if right.poly.is_zero:
                raise ModelError("undefined_expression", "Division by zero.")
            dim = cast(Dimension, tuple(a - b for a, b in zip(left.dimension, right.dimension)))
            inverse = sp.expand(1 / right.poly.TC())
            return _Quantity(_bounded(left.poly.mul_ground(inverse)), dim)
        raise ModelError("expression_syntax", "Use only +, -, *, / or **.")

    def _power(self, base: _Quantity, node: ast.AST) -> _Quantity:
        sign = 1
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            sign = -1 if isinstance(node.op, ast.USub) else 1
            node = node.operand
        if not isinstance(node, ast.Constant) or type(node.value) is not int or abs(node.value) > 4:
            raise ModelError(
                "unsupported_model", "Exponent must be an integer literal from -4 to 4."
            )
        power = sign * node.value
        if power <= 0:
            if base.poly.is_zero:
                raise ModelError("undefined_expression", f"Zero to the power {power} is undefined.")
            if base.poly.total_degree() != 0:
                raise ModelError(
                    "unsupported_model", "Nonpositive powers require a known nonzero base."
                )
        if power * base.poly.total_degree() > _MAX_DEGREE:
            raise ModelError("unsupported_model", "Intermediate polynomial degree exceeds four.")
        poly = self._poly(sp.expand(base.poly.TC() ** power)) if power < 0 else base.poly**power
        return _Quantity(_bounded(poly), cast(Dimension, tuple(n * power for n in base.dimension)))

    def residuals(self, relations: list[dict], label: str) -> list[sp.Poly]:
        result = []
        for index, relation in enumerate(relations):
            try:
                left, right = self.parse(relation["lhs"]), self.parse(relation["rhs"])
                _common_dimension(left, right)
                result.append(_bounded(left.poly - right.poly))
            except ModelError as exc:
                raise ModelError(exc.code, f"{label}[{index}]: {exc.details}") from exc
        return result


def _candidates(equations: list[sp.Poly], unknowns: tuple) -> list[dict]:
    active = []
    for i, poly in enumerate(equations):
        if poly.is_zero:
            continue
        if poly.total_degree() == 0:
            raise ModelError("contradiction", f"equations[{i}] requires {poly.TC()} = 0.")
        active.append(poly)
    if not unknowns:
        return [{}]
    if not active:
        raise ModelError("underdetermined", "No equation determines the unknowns.")
    if len(unknowns) == 1:
        common = active[0]
        for poly in active[1:]:
            common = common.gcd(poly)
        if common.degree() == 0:
            raise ModelError(
                "contradiction", "The equations have no common root (polynomial GCD is constant)."
            )
        if common.degree() > 2:
            raise ModelError(
                "unsupported_model", "Exact univariate solving supports degrees one and two."
            )
        roots = sp.roots(common)
        if sum(roots.values()) != common.degree():
            raise ModelError("unverified", "The exact root list is incomplete.")
        return [{unknowns[0]: root} for root in sorted(roots, key=sp.default_sort_key)]
    if any(p.total_degree() > 1 for p in active):
        raise ModelError("unsupported_model", "Multiple unknowns require a linear system.")
    matrix, rhs = sp.linear_eq_to_matrix([p.as_expr() for p in active], unknowns)
    rows = sp.linsolve((matrix, rhs), unknowns)
    if rows is sp.EmptySet:
        raise ModelError("contradiction", "The augmented linear system is inconsistent.")
    row = next(iter(rows))
    if any(value.free_symbols for value in row):
        raise ModelError("underdetermined", "The linear system admits free parameters.")
    return [dict(zip(unknowns, row))]


def _verify(polys: list[sp.Poly], values: dict, *, conservation: bool = False) -> list[str]:
    residuals = []
    for index, poly in enumerate(polys):
        residual = sp.simplify(poly.as_expr().subs(values))
        if residual.is_zero is not True:
            if conservation and residual.is_zero is False:
                raise ModelError(
                    "conservation_failed",
                    f"conservation[{index}] has residual {residual} at {values}.",
                )
            raise ModelError(
                "unverified", f"Cannot prove a zero residual for {poly.as_expr()} at {values}."
            )
        residuals.append("0")
    return residuals


def solve_model(model: dict) -> dict:
    """Return complete exact witnesses, or raise ModelError with a stable diagnosis."""
    try:
        return _solve_model(model)
    except ModelError:
        raise
    except Exception as exc:
        raise ModelError("unverified", "The exact solver could not verify this model.") from exc


def _solve_model(model: dict) -> dict:
    try:
        validate_structure(model)
    except ValueError as exc:
        raise ModelError("schema_error", str(exc)) from exc
    variables = model["variables"]
    names = {v["name"]: v for v in variables}
    goal = model["goal"]
    if goal not in names:
        raise ModelError("unknown_variable", f"Goal {goal!r} is undeclared.")
    # Check names before using them as polynomial generators.
    if len(names) != len(variables):
        raise ModelError("invalid_variable", "Variable declarations must have unique names.")
    expressions = _Expressions(variables)
    equations = expressions.residuals(model["equations"], "equations")
    laws = expressions.residuals(model["conservation"], "conservation")
    witnesses, solutions = [], set()
    candidates = _candidates(equations, expressions.unknowns)
    for values in candidates:
        if not all(_in_domain(v, names[str(k)]["domain"]) for k, v in values.items()):
            continue
        witnesses.append(
            {
                "values": {str(k): str(v) for k, v in values.items()},
                "equation_residuals": _verify(equations, values),
                "conservation_residuals": _verify(laws, values, conservation=True),
            }
        )
        solutions.add(expressions.names[goal].poly.as_expr().subs(values))
    if not witnesses:
        raise ModelError("contradiction", f"All exact roots {candidates} violate declared domains.")
    return {
        "status": "solved",
        "goal": goal,
        "unit": names[goal]["unit"],
        "solutions": [str(v) for v in sorted(solutions, key=sp.default_sort_key)],
        "checks": {
            "dimensions": True,
            "equations_verified": len(equations),
            "conservation_verified": len(laws),
            "witnesses": witnesses,
        },
    }


class MathEngine:
    """Exact model solving plus double-precision complex arrays and FFT diagnostics."""

    solve = staticmethod(solve_model)

    @staticmethod
    def _array(values) -> np.ndarray:
        samples = np.asarray(values, dtype=np.complex128)
        if not samples.size or not np.isfinite(samples).all():
            raise ValueError("Expected finite complex128 values.")
        return samples

    @classmethod
    def magnitude(cls, values) -> np.ndarray | np.float64:
        with np.errstate(over="ignore"):
            magnitudes = np.abs(cls._array(values))
        if not np.isfinite(magnitudes).all():
            raise ValueError("Magnitude exceeds floating-point range.")
        return magnitudes

    @classmethod
    def phase(cls, values) -> np.ndarray | np.float64:
        """Principal phase in radians. NumPy assigns a phase convention to zero."""
        return np.angle(cls._array(values))

    @classmethod
    def fft(cls, values, sample_interval: float = 1.0) -> tuple[np.ndarray, np.ndarray]:
        """Return signed frequencies (Hz for intervals in s) and complex DFT coefficients."""
        samples = cls._array(values)
        if samples.ndim != 1 or samples.size < 2:
            raise ValueError("FFT needs at least two uniformly spaced samples in one dimension.")
        if not math.isfinite(sample_interval) or sample_interval <= 0:
            raise ValueError("Sample interval must be positive and finite.")
        with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
            frequency = np.fft.fftfreq(samples.size, d=sample_interval)
            spectrum = np.fft.fft(samples)
        if not np.isfinite(spectrum).all() or not np.isfinite(frequency).all() or frequency[1] == 0:
            raise ValueError("FFT or frequency bins exceed floating-point range.")
        return frequency, spectrum

    @classmethod
    def dominant_period(cls, values, sample_interval: float = 1.0) -> float:
        """Estimate the period of the strongest non-DC Fourier bin."""
        samples = cls._array(values)
        frequency, spectrum = cls.fft(samples, sample_interval)
        if np.all(samples == samples[0]):
            raise ValueError("A constant signal has no measurable oscillation period.")
        oscillations = spectrum[1:]
        scale = max(np.max(np.abs(oscillations.real)), np.max(np.abs(oscillations.imag)))
        if scale == 0:
            raise ValueError("No nonzero oscillating Fourier component.")
        amplitudes = np.hypot(oscillations.real / scale, oscillations.imag / scale)
        index = 1 + int(np.argmax(amplitudes))
        with np.errstate(over="ignore"):
            period = float(1 / abs(frequency[index]))
        if not math.isfinite(period):
            raise ValueError("Period exceeds floating-point range.")
        return period
