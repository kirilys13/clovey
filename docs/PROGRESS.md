# Progress

## Current milestone

Stage 3 is complete in the local repository at `outputs/clovey`. The project
brand is cloveY and its primary mark is Waypoint. Technical names use `clovey`.
The rename is a separate commit on top of the Stage 0 history. The brand guide
and offline preview are available in [BRAND.md](BRAND.md) and
[preview.html](../design/preview.html).

## Stage 1

- Checked public name availability before changing the distribution and
  repository name. Related questions and source links are in
  [OPEN_QUESTIONS.md](OPEN_QUESTIONS.md#name-availability).
- Preserved all 12 original Clover, Saddle and Ribbon SVGs and their preview
  in `design/archive/`. The owner rejected Saddle at 16 px.
- Built the Axis, Waypoint and Three Rays studies from the requested lowercase
  `i` and isometric axes. Promoted Waypoint and archived Axis. Both active concepts have color and monochrome exports for each theme.
- Defined palette, typography, spacing, radii and motion tokens. The local
  preview includes an opt-in warped grid that respects reduced motion.
- Inspected the active SVGs at 16 and 512 pixels and tested the preview
  with keyboard access at desktop and narrow widths. The CI workflow checks
  that generated files and contrast remain consistent.

## Stage 0 recap

- Added the project configuration, CPU checks, CI workflow, license and documentation.
- Reproduced the zero-power diagnostic, unbounded converter patterns, inconsistent
  text syntax and escaping symbolic backend exceptions.
- Added exact algebra regression cases, schema boundaries and an AI-free translator
  substitute. Reviewed division, symbolic zero powers and zero residuals.
- Updated the local WDDM probe to use an explicit PCI bus ID and checked it on
  Windows with an NVIDIA GTX 1660.

## Stage 0 verification

- A clean install on Windows with Python 3.13.2 passed 116 tests with one optional
  converter test skipped. Ruff lint, Ruff format and mypy passed.
- With the existing llama-cpp-python 0.3.37 converter source on the Python path,
  all 117 tests passed without loading its native DLL or a model.
- The 69 solver tests also passed on SymPy 1.13.3. Division by a zero
  polynomial already produced the expected diagnosis before the fix.
- A source distribution and wheel built successfully. The source distribution
  contains the docs, test fixtures and WDDM probe. Actionlint accepted the workflow.

## Stage 2

- Added the importable calculation package, formula and constants JSON files,
  validation with Pint, and JSON-serializable result passports.
- Implemented six formulas. Added dated, pinned versions of Weber's chapters and
  checked vis-viva and Hohmann against Curtis's first printed edition.
- Verified the local module with independent SciPy numerical tests and
  Hypothesis property tests. The runtime has its own RK4 verification and
  uses no development-only packages.
- Recorded reference constant conventions, scope and individual numerical
  check limits in [DECISIONS.md](DECISIONS.md) and
  [VERIFICATION.md](VERIFICATION.md).

## Stage 3

- Added published numerical examples for six formulas, three Earth reference
  checks, and a direct review of the DE440 GM and WGS 84 radius.
- Added the offline Windows desktop application using Qt Widgets. It has the
  orbital calculator, a persistent result passport, local history and
  Markdown export. The app uses the cloveY brand and Waypoint window icon.
- Verified the optional grid, both themes, keyboard navigation and text scaling.
  Built the per-user Windows x64 installer with the Qt license and source notices.
  [Verification register](VERIFICATION.md#stage-3-desktop-checks).

## First publication preparation

- Prepared the Waypoint profile avatar, English repository description, topics
  and source-only alpha release notes. The project owner reports that the
  empty public repository `kirilys13/clovey` is ready for the first push.
  [Publication guide](PUBLISHING.ru.md) · [Draft GitHub copy](GITHUB_RELEASE_DRAFT.md).

## What is pending

- The GitHub Actions matrix is pending its first hosted run. The repository has no
  configured remote.
- Name and trademark clearance remain open for public release. A manual
  Windows Narrator reading session and a clean-machine deployment check
  remain open.
- The inherited CUDA translator needs its separately installed working native
  backend for full generation validation. Its pure Python grammar converter was
  exercised using release 0.3.37.

## Resume

1. Read [DECISIONS.md](DECISIONS.md) and [VERIFICATION.md](VERIFICATION.md).
2. Run the Python verification commands in [README.md](../README.md) and the
   design consistency check in [BRAND.md](BRAND.md).
3. Review the Windows desktop application with the project owner before
   opening Stage 4.
