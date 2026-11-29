# cloveY

> [!WARNING]
> **Educational tool only. Do not use cloveY for flight or other safety-critical decisions.**
>
> **Только для обучения. Не используйте cloveY для лётных и иных решений, критичных для безопасности.**
>
> The software is provided without warranties under section 7 of the
> [Apache License 2.0](LICENSE).

[Читать README на русском](README.ru.md)

cloveY is an open-source project for local, verifiable aerospace engineering calculations.
Its goal is to show the formula, source, assumptions, scope and verification behind
each result. Installed code runs locally without an account or usage analytics.

cloveY was developed with the help of AI assistants, including Codex and Claude.

The current milestone contains a Windows desktop calculator, an orbital
calculation library with result passports and the original exact polynomial
equation checker. All three work locally. The experimental translator requires
a separately installed local CUDA backend and GGUF model.

## Windows desktop application

Run `clovey-setup-x64.exe` to install for your Windows account and open **cloveY**
from the Start menu. The installed application works offline without a Python
installation. The installer produced by this repository is unsigned.

From a source checkout, install once and start the application with one command
each. Use the same Windows Python for both commands.

```powershell
python -m pip install -e ".[desktop]"
python -m clovey
```

Choose **Orbital mechanics**, enter values and select units. The calculation
screen keeps a compact result passport with expandable checks, assumptions,
and sources. Choose **English** or **Русский** to switch the app and passport.
Export the result and passport with **Export Markdown…**. **History** shows
key inputs and results and can open or clear earlier calculations. History
and preferences are stored under
`%LOCALAPPDATA%\clovey`. Uninstalling leaves these files for a future installation.
The optional warped grid is static in both color themes.

## Build the Windows installer

Use x64 Windows Python and [NSIS 3.13](https://nsis.sourceforge.io/Download).
Run from the repository root. If `makensis.exe` is outside `PATH`, pass its full
path with `-MakeNsis`.

```powershell
python -m pip install -e ".[windows-build]"
powershell -ExecutionPolicy Bypass -File packaging/build_windows.ps1
```

The build produces `dist\clovey-setup-x64.exe` and a runnable folder at
`dist\clovey\`. The installed Qt files can be replaced with ABI-compatible
libraries. The bundle includes the relevant licenses and source links. The
toolkit comparison is in [DECISIONS.md](docs/DECISIONS.md#stage-3-desktop-toolkit-2026-11-29).

## Install and check

On Windows, open PowerShell in the repository and use Python 3.11 or newer.
The first install retrieves dependencies. All four checks then run offline.
pytest gives each default run a unique temporary directory in the project.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
.\.venv\Scripts\python.exe -m mypy
```

On Linux or macOS, create the environment with `python3 -m venv .venv` and use
`.venv/bin/python` for each subsequent command.

## Calculate an orbital result

```python
import json

from clovey import Quantity, calculate, constant

result = calculate(
    "orbital_period",
    mu=constant("earth_gm"),
    semi_major_axis=Quantity(7000, "km"),
    eccentricity=Quantity(1, "percent"),
)
print(json.dumps(result.to_dict(), indent=2))
```

The six IDs are `rocket_equation`, `circular_speed`, `escape_speed`, `vis_viva`,
`orbital_period` and `hohmann_transfer`. Use `list_formulas()` to inspect required
inputs and `list_constants()` for named reference values. Supply explicit units
with `Quantity`. Outputs and normalized inputs use the registry's SI units.
An invalid request raises `CalculationError` with a stable `code` and explanation.

Orbital radii are measured from the central body's center. When the catalogue
Earth GM is used, its WGS 84 equatorial reference radius is applied unless the
caller supplies `central_body_radius`. For an arbitrary GM with no body radius,
the caller must confirm surface clearance. The period and vis-viva functions
cover bound orbits. Equal radii in a Hohmann calculation mean no maneuver.

The passport distinguishes the formula's evidence from the check for this
particular result. A check outside its numerical budget is reported as
`unverified`. SciPy and Hypothesis are only needed for the development tests.
[Verification register](docs/VERIFICATION.md#stage-2-formulas).

## Check a model without AI

```python
from stage1_math_engine import solve_model

result = solve_model({
    "variables": [{"name": "x", "unit": "1", "domain": "real", "value": None}],
    "equations": [{"lhs": "3*x-5", "rhs": "4"}],
    "conservation": [],
    "goal": "x",
})
print(result["solutions"])  # ['3']
```

The diagnostic example is ordinary algebra. Adding five to each side and dividing
by three gives the expected solution. The checker supports intermediate polynomial
degree up to four, exact single-variable equations through degree two after reduction
and exact linear systems. It accepts decimal text and a fixed set of SI units.

## Optional Windows GPU diagnostic

Use the PCI bus ID of the NVIDIA adapter you want to measure.

```powershell
nvidia-smi --query-gpu=name,pci.bus_id --format=csv,noheader
$pci = Read-Host 'Enter the PCI bus ID shown above'
.\.venv\Scripts\python.exe tools/wddm_probe.py --pci-bus-id $pci
```

The probe displays local VRAM figures around a temporary 16 MiB allocation. Its
readings stay on your machine.

## Project records

- [Visual identity](docs/BRAND.md) and [offline design preview](design/preview.html)
- [Decisions](docs/DECISIONS.md)
- [Verification](docs/VERIFICATION.md)
- [Dependencies and licenses](docs/DEPENDENCIES.md)
- [Third-party notices](NOTICE), [contributing](CONTRIBUTING.md) and [security reporting](SECURITY.md)
- [GitHub publication guide in Russian](docs/PUBLISHING.ru.md)
- [Open questions](docs/OPEN_QUESTIONS.md)
- [Progress and next steps](docs/PROGRESS.md)
