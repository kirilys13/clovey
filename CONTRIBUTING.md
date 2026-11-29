# Contributing to cloveY

Open an issue to discuss a change, then submit a focused pull request.
Describe the behavior you observed, the behavior you expected, and how to
reproduce it. Use the **Incorrect formula or numerical result** issue form
for physics or numerical discrepancies.

For a formula change, include its assumptions, units and validity range.
Update the formula registry and verification register. Use a published worked
example, an independent numerical calculation, or both as evidence. Identify
the edition, section, page or equation number when available.
See [VERIFICATION.md](docs/VERIFICATION.md).

Use Python 3.11 or newer in a virtual environment. Install `.[dev,desktop]` on
Windows to run the GUI checks, or `.[dev]` for the core checks. Run the same
checks as CI before requesting review.

```text
python -m pytest
python -m ruff check .
python -m ruff format --check .
python -m mypy
python design/build_assets.py --check
```

Use synthetic inputs in issues and tests. Remove personal paths, identifiers
and credentials from logs and screenshots. Generated installers, virtual
environments and local history databases belong in local storage.
See [SECURITY.md](SECURITY.md) for private reporting.
