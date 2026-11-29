"""Public data carried by the orbital calculation API."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Literal, Mapping

FormulaStatus = Literal["verified", "cross-checked", "unverified"]
CheckStatus = Literal["passed", "failed", "unverified"]
CheckKind = Literal["independent_numerical", "consistency", "not_performed"]


class CalculationError(ValueError):
    """An invalid calculation request with a stable diagnostic code."""

    def __init__(self, code: str, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(message)


@dataclass(frozen=True, slots=True)
class Quantity:
    value: float
    unit: str


@dataclass(frozen=True, slots=True)
class Source:
    author: str
    title: str
    locator: str
    url: str
    accessed: str
    version_url: str | None = None
    edition: str | None = None
    kind: str = "web"


@dataclass(frozen=True, slots=True)
class Field:
    id: str
    unit: str
    dimension: str
    optional: bool = False


@dataclass(frozen=True, slots=True)
class FormulaEvidence:
    numerical_test: str
    published_test: str
    published_source: str


@dataclass(frozen=True, slots=True)
class Formula:
    id: str
    version: int
    name: str
    equation: str
    inputs: tuple[Field, ...]
    outputs: tuple[Field, ...]
    assumptions: tuple[str, ...]
    applicability: tuple[str, ...]
    sources: tuple[Source, ...]
    status: FormulaStatus
    evidence: FormulaEvidence | None = None


@dataclass(frozen=True, slots=True)
class Constant:
    id: str
    name: str
    quantity: Quantity
    dimension: str
    year: int
    time_scale: str
    note: str
    source: Source


@dataclass(frozen=True, slots=True)
class Comparison:
    name: str
    calculated: float
    reference: float
    tolerance: float
    unit: str


@dataclass(frozen=True, slots=True)
class Verification:
    status: CheckStatus
    method: str
    detail: str
    comparisons: tuple[Comparison, ...] = ()
    kind: CheckKind = "not_performed"


@dataclass(frozen=True, slots=True)
class ResultPassport:
    formula_id: str
    formula_version: int
    formula_name: str
    equation: str
    formula_status: FormulaStatus
    status: FormulaStatus
    inputs: Mapping[str, Quantity]
    normalized_inputs: Mapping[str, Quantity]
    outputs: Mapping[str, Quantity]
    assumptions: tuple[str, ...]
    applicability: tuple[str, ...]
    sources: tuple[Source, ...]
    constants: tuple[Constant, ...]
    verification: Verification
    evidence: FormulaEvidence | None = None

    def to_dict(self) -> dict[str, Any]:
        """Return a copy suitable for standard JSON serialization."""
        return {
            "formula_id": self.formula_id,
            "formula_version": self.formula_version,
            "formula_name": self.formula_name,
            "equation": self.equation,
            "formula_status": self.formula_status,
            "status": self.status,
            "inputs": {key: asdict(value) for key, value in self.inputs.items()},
            "normalized_inputs": {
                key: asdict(value) for key, value in self.normalized_inputs.items()
            },
            "outputs": {key: asdict(value) for key, value in self.outputs.items()},
            "assumptions": list(self.assumptions),
            "applicability": list(self.applicability),
            "sources": [asdict(source) for source in self.sources],
            "constants": [asdict(constant) for constant in self.constants],
            "verification": asdict(self.verification),
            "evidence": asdict(self.evidence) if self.evidence is not None else None,
        }
