"""Local desktop history and a common presentation for passports and exports."""

from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from clovey import CalculationError, formula
from clovey.desktop_locale import display_unit, formula_title, tr

PASSPORT_STATUSES = {"verified", "cross-checked", "unverified"}
CHECK_STATUSES = {"passed", "failed", "unverified"}
FIELD_LABELS = {
    "mu": "Gravitational parameter (GM)",
    "radius": "Distance from center",
    "central_body_radius": "Surface radius",
    "semi_major_axis": "Semimajor axis",
    "eccentricity": "Eccentricity",
    "departure_radius": "Departure radius",
    "arrival_radius": "Arrival radius",
    "delta_v": "Velocity change (Δv)",
    "departure_delta_v": "Departure impulse (Δv)",
    "arrival_delta_v": "Arrival impulse (Δv)",
    "total_delta_v": "Total Δv",
}


def label(field: str, language: str = "en") -> str:
    return tr(FIELD_LABELS.get(field, field.replace("_", " ").capitalize()), language)


def quantity(value: float, unit: str, language: str = "en", *, digits: int = 12) -> str:
    number = format(value, f".{digits}g")
    if language == "ru":
        number = number.replace(".", ",")
    return number if unit == "dimensionless" else f"{number} {display_unit(unit, language)}"


def check_kind(passport: dict[str, Any]) -> str:
    verification = passport["verification"]
    kind = verification.get("kind")
    if isinstance(kind, str) and kind in {"independent_numerical", "consistency", "not_performed"}:
        return kind
    # Previously saved passports carried only the method and comparisons.
    method = verification["method"]
    if method in {"Radial Newtonian force balance", "Equal-orbit boundary"}:
        return "consistency"
    if method.startswith(("Composite Simpson integration", "Newtonian two-body RK4")):
        return "independent_numerical"
    return "not_performed"


def formula_evidence(passport: dict[str, Any]) -> dict[str, str]:
    stored = passport.get("evidence")
    fields = ("numerical_test", "published_test", "published_source")
    if isinstance(stored, dict) and all(
        isinstance(stored.get(key), str) and stored[key] for key in fields
    ):
        return {key: stored[key] for key in fields}
    try:
        historical = formula(passport["formula_id"])
    except (KeyError, CalculationError):
        return {}
    if historical.version == passport.get("formula_version") and historical.evidence:
        return asdict(historical.evidence)
    return {}


def result_status(passport: dict[str, Any]) -> str:
    status = passport.get("status")
    evidence = passport.get("formula_status")
    verification = passport.get("verification")
    check = verification.get("status") if isinstance(verification, dict) else None
    if (
        not isinstance(status, str)
        or status not in PASSPORT_STATUSES
        or not isinstance(evidence, str)
        or evidence not in PASSPORT_STATUSES
        or not isinstance(check, str)
        or check not in CHECK_STATUSES
    ):
        raise ValueError("The saved result does not contain a recognized verification status.")
    if status == "unverified" or evidence == "unverified" or check != "passed":
        return "unverified"
    if check_kind(passport) == "consistency":
        return "cross-checked"
    if status == "verified":
        if check_kind(passport) != "independent_numerical" or not formula_evidence(passport):
            return "unverified"
    return status


def check_title(passport: dict[str, Any]) -> str:
    return {
        "consistency": "Consistency check",
        "independent_numerical": "Independent numerical check",
        "not_performed": "Result check",
    }[check_kind(passport)]


def status_lines(passport: dict[str, Any], language: str = "en") -> tuple[str, str, bool]:
    status = result_status(passport)
    warning = status == "unverified"
    heading = tr("UNVERIFIED — review before use" if warning else status.capitalize(), language)
    title = check_title(passport)
    if title == "Independent numerical check":
        title = "Independent check"
    check = tr(passport["verification"]["status"], language)
    evidence = tr(passport["formula_status"].capitalize(), language)
    detail = f"{tr(title, language)}: {check} · {tr('Formula evidence', language)}: {evidence}"
    return heading, detail, warning


def _quantities(entries: dict[str, Any], language: str, *, digits: int = 12) -> list[str]:
    return [
        f"{label(key, language)}: {quantity(item['value'], item['unit'], language, digits=digits)}"
        for key, item in entries.items()
    ]


def passport_sections(passport: dict[str, Any], language: str = "en") -> dict[str, list[str]]:
    """Describe inputs, evidence and actual comparisons without loading any URLs."""
    verification = passport["verification"]
    comparisons = []
    for item in verification["comparisons"]:
        unit = item["unit"]
        comparisons.append(
            tr(
                "{name}: calculated {value}, reference {reference}, absolute tolerance {tolerance}",
                language,
            ).format(
                name=label(item["name"], language),
                value=quantity(item["calculated"], unit, language),
                reference=quantity(item["reference"], unit, language),
                tolerance=quantity(item["tolerance"], unit, language),
            )
        )
    sources = []
    for source in passport["sources"]:
        edition = (
            f" · {tr('Edition', language)}: {tr(source['edition'], language)}"
            if source.get("edition")
            else ""
        )
        sources.append(
            f"{source['author']}, {source['title']}{edition}. {tr(source['locator'], language)}. "
            f"{tr('Accessed {date}.', language).format(date=source['accessed'])}\n"
            f"{source.get('version_url') or source['url']}"
        )
    constants = [
        f"{tr(item['name'], language)}: "
        f"{quantity(item['quantity']['value'], item['quantity']['unit'], language)}. "
        f"{tr(item['time_scale'], language)}. {item['source']['title']} ({item['year']}), "
        f"{tr(item['source']['locator'], language)}.\n{item['source'].get('version_url') or item['source']['url']}"
        for item in passport["constants"]
    ]
    method = [tr(verification[key], language) for key in ("method", "detail")]
    if check_kind(passport) == "consistency":
        explanation = (
            "This balance reuses the speed equation. It checks consistency and does not independently confirm this result."
            if passport["formula_id"] == "circular_speed"
            else "This check confirms the zero-transfer boundary without integrating an orbit."
        )
        method.append(tr(explanation, language))
    evidence = formula_evidence(passport)
    tests = []
    if evidence:
        tests = [
            tr("These tests cover reference cases. They are not rerun for these inputs.", language),
            f"{tr('Independent numerical test', language)}\n{evidence['numerical_test']}",
            f"{tr('Published example test', language)}\n{evidence['published_test']}\n{tr(evidence['published_source'], language)}",
        ]
    return {
        check_title(passport): method,
        "Compared quantities": comparisons
        or [tr("No numerical comparison is available.", language)],
        "Formula evidence": tests,
        "Assumptions": [tr(line, language) for line in passport["assumptions"]],
        "Applicability": [tr(line, language) for line in passport["applicability"]],
        "Source": sources,
        "Inputs as entered": _quantities(passport["inputs"], language),
        "Normalized inputs": _quantities(passport["normalized_inputs"], language),
        "Constants": constants,
        "Formula": [
            f"{passport['formula_id']} v{passport['formula_version']}",
            passport["equation"],
        ],
    }


def result_lines(passport: dict[str, Any], language: str = "en", *, digits: int = 12) -> list[str]:
    return _quantities(passport["outputs"], language, digits=digits)


def passport_markdown(passport: dict[str, Any], language: str = "en") -> str:
    heading, detail, _ = status_lines(passport, language)
    lines = [
        f"# {formula_title(passport['formula_name'], language)}",
        "",
        f"**{heading}**",
        "",
        detail,
        "",
    ]
    items = [
        ("Result", result_lines(passport, language)),
        *passport_sections(passport, language).items(),
    ]
    for title, entries in items:
        if entries:
            lines.extend([f"## {tr(title, language)}", ""])
            for entry in entries:
                lines.append("- " + entry.replace("\n", "\n  "))
            lines.append("")
    return "\n".join(lines)


_SUMMARY_FIELDS = {
    "rocket_equation": (("initial_mass", "m₀"), ("final_mass", "m₁")),
    "circular_speed": (("radius", "r"),),
    "escape_speed": (("radius", "r"),),
    "vis_viva": (("radius", "r"), ("semi_major_axis", "a")),
    "orbital_period": (("semi_major_axis", "a"), ("eccentricity", "e")),
    "hohmann_transfer": (("departure_radius", "r₁"), ("arrival_radius", "r₂")),
}


def history_summary(passport: dict[str, Any], language: str) -> str:
    def compact(item: dict[str, Any]) -> str:
        return quantity(item["value"], item["unit"], language, digits=6)

    values = passport["inputs"]
    fields = _SUMMARY_FIELDS.get(passport["formula_id"], ())
    inputs = [f"{symbol} = {compact(values[key])}" for key, symbol in fields if key in values]
    outputs = passport["outputs"]
    result = outputs.get("total_delta_v") or next(iter(outputs.values()))
    return f"{' · '.join(inputs)} → {compact(result)}"


class History:
    def __init__(self, path: Path) -> None:
        self.path = path

    def _connect(self) -> sqlite3.Connection:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.path)
        try:
            connection.execute(
                """CREATE TABLE IF NOT EXISTS results (
                    id INTEGER PRIMARY KEY,
                    saved_at TEXT NOT NULL,
                    name TEXT NOT NULL,
                    status TEXT NOT NULL,
                    passport TEXT NOT NULL
                )"""
            )
        except sqlite3.Error:
            connection.close()
            raise
        return connection

    def add(self, passport: dict[str, Any]) -> None:
        status = result_status(passport)
        payload = json.dumps(passport, ensure_ascii=False, allow_nan=False)
        timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with closing(self._connect()) as connection, connection:
            connection.execute(
                "INSERT INTO results(saved_at, name, status, passport) VALUES (?, ?, ?, ?)",
                (
                    timestamp,
                    passport["formula_name"],
                    status,
                    payload,
                ),
            )

    def entries(self) -> list[tuple[int, str, str, str]]:
        with closing(self._connect()) as connection:
            return connection.execute(
                "SELECT id, saved_at, name, status FROM results ORDER BY id DESC"
            ).fetchall()

    def snapshots(self) -> list[tuple[int, str, str]]:
        with closing(self._connect()) as connection:
            return connection.execute(
                "SELECT id, saved_at, passport FROM results ORDER BY id DESC"
            ).fetchall()

    def read(self, entry_id: int) -> dict[str, Any]:
        with closing(self._connect()) as connection:
            row = connection.execute(
                "SELECT passport FROM results WHERE id = ?", (entry_id,)
            ).fetchone()
        if row is None:
            raise ValueError("This result is no longer in the history.")
        passport = json.loads(row[0])
        if not isinstance(passport, dict):
            raise ValueError("The saved passport is invalid.")
        status_lines(passport)
        return passport

    def clear(self) -> None:
        with closing(self._connect()) as connection, connection:
            connection.execute("DELETE FROM results")
