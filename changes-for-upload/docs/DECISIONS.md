# Engineering decisions

## CI tool versions and import grouping

The `dev` extra pins Ruff, mypy, pytest, Hypothesis and SciPy. It now also
pins jsonschema to 4.26.0 so CI and local checks use the same validator.
The runtime install retains the supported jsonschema version range. Run the
checks from the environment where the `dev` extra was installed. Ruff
also checks its own version against the configured pin.

Ruff treats `conftest` and `stage1_math_engine` as first-party imports.
With Ruff 0.15.4 and both `conftest.py` files present, automatic detection
classified both imports as first-party and reproduced I001. With only
`tests/conftest.py` present, automatic detection classified `conftest` as
third-party and accepted the old import block. Explicit classification keeps
the grouping stable across checkout layouts.

The CI pytest step sets Qt's offscreen platform so the Windows job can
construct desktop widgets without depending on an interactive Windows session.

## Stage 3 review

- Assign unique project-local pytest directories per invocation. A fixed
  directory can belong to a different account or a concurrent run on Windows.
  Keep explicit pytest directory overrides available.
- Separate the check for an individual calculation from evidence for the
  formula. The circular force balance and the equal-orbit transfer boundary
  are consistency checks. Formula evidence names both the independent
  numerical test and the published example test. Historical passports receive
  the same distinction when opened.
- Store desktop language as a preference and translate the current form,
  result, history and Markdown export in place. Keep source names, test IDs,
  formulas and SI symbols recognizable across languages.

## Stage 3 desktop toolkit (2026-11-29)

The application uses Qt Widgets through PySide6 Essentials. The options appear
in the owner's priority order.

| Criterion | Tkinter/ttk | PySide6 Essentials | pywebview in its own window |
| --- | --- | --- | --- |
| Brand fidelity | Palette control. SVG and bundled Inter require extra platform-specific asset handling. | Direct SVG rendering, bundled Inter and the original theme tokens. The optional preview grid is static. | CSS offers the closest reuse of the original preview, including `prefers-reduced-motion`. |
| Offline and no ports | Native widgets need no server. | Native widgets, local data and local assets need no server. | Inline HTML and a Python bridge can run with the server disabled. The Windows browser runtime adds its own lifecycle and network surface. |
| Open redistribution | Permissive Tcl/Tk terms require notices. | LGPLv3 allows an Apache-2.0 application with replaceable Qt files, notices and access to the library sources. | BSD-3-Clause for pywebview. The Windows browser runtime has separate terms. |
| Accessibility | Keyboard and scaling can be implemented. Windows Narrator integration is uncertain. | Standard widgets expose an accessibility tree. Labels, focus, contrast and text scaling can be checked. | Semantic HTML can expose accessible controls. Focus must work across the host window and browser content. |
| Footprint | Smallest. Tcl/Tk typically ships with Windows Python. | Larger. Essentials and Shiboken suffice. | Python bridge dependencies plus WebView2. A fixed runtime increases distribution size. |
| Windows package | PyInstaller can include Tcl/Tk. | PyInstaller bundles a folder and NSIS installs it with replaceable Qt files. | Packaging also needs a provisioned WebView2 Runtime on Windows. |

Qt covers both brand themes with the original assets and provides accessible
native controls without a browser runtime. Tkinter needs more manual work to
meet the branding and accessibility goals. pywebview adds a browser runtime
and bridge. The application stores history in per-user SQLite and exports
Markdown. The per-user installer keeps Qt files outside the launcher archive.
[Dependency licenses](DEPENDENCIES.md#desktop-and-windows-packaging).

## D001. Keep the prototype imports and add a standard Python project

**Chosen.** Keep the existing top-level modules and explicitly list them in
`pyproject.toml`. Use `requirements.txt` as the single list of inherited runtime
requirements. Keep tests, documentation and diagnostic programs in `tests/`, `docs/`
and `tools/`. Import the original files into a new local Git repository.

**Options.** Keep loose scripts, introduce a package layout now, or keep the public
imports and add packaging metadata.

**Reason.** A standard install and a separate test directory make the prototype easy
to check. Existing callers continue to import the same modules. A later formula
library can use a package layout of its own.

## D002. Use Apache License 2.0

**Chosen.** Use the standard Apache 2.0 text. Section 7 supplies the warranty
disclaimer. The README states the intended educational and preliminary use. The
desktop milestone will display the same warning.

**Options.** MIT and Apache 2.0 both permit reuse and modification, including
commercial reuse. MIT is shorter and requires retaining its copyright and license
notice. Apache 2.0 expressly grants patent rights from contributors and includes
rules for marking modified files and carrying forward applicable notices.

**Reason.** The explicit patent terms give future contributors and users clearer
terms. A project `NOTICE` is unnecessary at this stage because there are no
third-party notice files from embedded source to carry forward. Dependencies are
installed separately. This explanation is project guidance. For legal advice,
consult a qualified lawyer.

[Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0) ·
[Open Source Initiative MIT text](https://opensource.org/license/mit)

## D003. Share text syntax and put length bounds in the generated grammar

**Chosen.** Keep the shared syntax in `model_syntax.py`, specify length limits in
both the patterns and the JSON Schema metadata, and keep the existing more flexible
decimal literal forms inside expressions. Use bounded digit runs to preserve decimal
notation with optional sign, fraction and exponent.

**Options.** Use schema length metadata alone, use a whole-string regex lookahead,
or express the limit using bounded repeats supported by the converter.

**Reason.** The tested converter takes the pattern branch before reading
`maxLength`, and its regexp subset does not support lookahead. Counting every sign,
point and exponent marker in the pattern makes the 24-character cap exact.

[llama-cpp-python 0.3.37 distribution](https://pypi.org/project/llama-cpp-python/0.3.37/) ·
[Converter implementation](https://github.com/abetlen/llama-cpp-python/blob/main/llama_cpp/llama_grammar.py)

## D004. Keep the equation checker conservative

**Chosen.** Classify evaluated `0**0` and negative powers of zero as
`undefined_expression`. Keep `x**0` outside the accepted subset while a base
remains symbolic. Expose unexpected solver exceptions as `ModelError` with
`unverified`, retaining the underlying exception as the cause.

**Options.** Simplify symbolic zero powers to one, use the existing unsupported
diagnostic for every nonpositive power of an unresolved or zero base, or distinguish
undefined arithmetic from unsupported symbolic expressions.

**Reason.** Simplifying `x**0` can lose the condition that the base is nonzero.
An unexpected dependency failure supplies no verified result. Existing diagnostic
codes remain useful to both callers and the translator.

## D005. Use a single CPU verification workflow

**Chosen.** Use pytest for tests, Ruff for lint and formatting, and mypy for type
checks. Run the same commands locally and on hosted Windows, Linux and macOS.

**Options.** Separate lint and formatter tools, a single tool for both, or manual
verification alone.

**Reason.** One tool covers style checks with a small dependency footprint.
The platform matrix provides coverage across the intended desktop systems.
The translator tests use a stub, so each platform can run them on a CPU.
Mypy uses each job's actual interpreter version because installed dependencies
can ship different syntax in their type information for different Python versions.

[GitHub Actions runner billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions)

## D006. Select the probe adapter explicitly

**Chosen.** Preserve the original standalone WDDM probe under `tools/` and require
`--pci-bus-id`. Accept the four- and eight-digit domain forms and use the WDDM node
reported for that adapter. Fail with a diagnostic when a driver call fails.

**Options.** Select the first NVIDIA adapter via NVML or pass an explicit adapter
reported by `nvidia-smi`.

**Reason.** An explicit selection is reproducible on machines with several GPUs.
The standalone probe can still run with the standard Python library and the
installed NVIDIA Windows driver.

[NVIDIA CUDA PCI bus lookup](https://docs.nvidia.com/cuda/archive/12.6.2/cuda-driver-api/group__CUDA__MEM.html) ·
[Microsoft WDDM video memory query](https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/d3dkmthk/nf-d3dkmthk-d3dkmtqueryvideomemoryinfo)

## D007. Adopt the original project name

**Historical decision.** The repository, local directory and Python distribution use `clovey`. D012 updates the display spelling. Record the rename as a new Git commit.

**Options.** Use the same name in the brand and distribution, or give the Python
distribution a suffix if the package index already has an exact match.

**Reason.** The owner chose the name and its casing before visual design began.
Both public PyPI endpoints returned HTTP 404 on 2026-11-28, so the metadata can
use the exact name. The brand spelling gives the owner a name that connects to
the proposed clover concept. [Naming checks and publication questions](OPEN_QUESTIONS.md#name-availability).

## D008. Select Saddle as the primary mark

**Historical decision.** D011 supersedes it after the owner's 16 px review.
[Original studies](../design/archive/).

**Chosen.** Use Saddle, with two diagonal coordinate arrows crossing a bowed mesh.
Keep Clover and Ribbon as alternate design concepts.

**Options.** Clover turns four quadrants into four petals. Saddle keeps the
curvature visible in the wireframe. Ribbon simplifies the sheet to one folded strip.

**Reason.** Saddle presents the coordinate system and curved surface in the same
silhouette. The arrow pair reads at icon size and the negative space holds in
monochrome. Clover ties directly to the name. A same-name entertainment product
already uses four-leaf imagery, so Saddle gives the primary mark a more distinct
visual direction. [Brand guide](BRAND.md) · [Public name checks](OPEN_QUESTIONS.md#name-availability).

## D009. Define two themes with semantic tokens

**Chosen.** Use a blue-black canvas, warm cream accents and muted blue-gray text
in the dark theme. Use warm paper, ink-blue accents and darker teal in the light
theme. Store roles, typography and spacing in JSON and generate the preview CSS
and static SVG colorways from it. Use the openly licensed Inter Variable 4.1
font for headings, body text and tabular values.

**Options.** Use colors directly in each asset, or use named roles. Use a
system-only font stack, or bundle a consistent open font with a system fallback.

**Reason.** Named roles let the future interface choose colors by meaning and
keep the contrast check tied to those roles. Explicit SVG colors work with
renderers that lack a theme API. Inter provides heavy display weights, readable
body text and tabular figures in one file. The font works offline and ships
with its original license. [Contrast criterion](https://www.w3.org/TR/WCAG22/#contrast-minimum) ·
[Inter license](../design/fonts/OFL-Inter.txt).

## D010. Make the warped grid static by default

**Chosen.** Use an original bowed coordinate grid as decoration. Let the user
enable a slow opacity pulse with a keyboard-accessible control. Stop the pulse
when the operating system requests reduced motion.

**Options.** Use moving points, move or warp the grid itself, or keep its geometry
fixed and vary opacity.

**Reason.** The grid connects to the mark and the user's curved-surface idea.
Fixed geometry keeps nearby text and controls steady. The user or system can
keep the motif still without losing any information.
[Reduced-motion technique](https://www.w3.org/WAI/WCAG22/Techniques/css/C39).

## D011. Adopt the isometric i mark

**Historical decision.** D012 records the later selection of Waypoint.

**Chosen.** Use Axis as the primary symbol. Its upright stroke crosses the
junction of two diagonal axis rays. Keep Waypoint and Three Rays as alternatives.
Retain the original studies and preview in `design/archive/`.

**Options.** Use the dot as the projected origin, place the glyph within three
rays, or make the upright glyph part of the projected axes.

**Reason.** The owner found Saddle too dense at 16 px and noted that the four-leaf
concept overlaps with a same-name app. The lower junction on Axis leaves a clear
gap below the dot and keeps the diagonal rays tied to one silhouette, including
in monochrome. The glyph refers to the imaginary unit and Cartesian unit vector.
The curved grid remains part of the preview background.
[Brand guide](BRAND.md) · [Name search](OPEN_QUESTIONS.md#name-availability).

## D012. Set the display spelling and primary mark

**Brand spelling: cloveY. Technical names: clovey.** Keeping the technical spelling avoids case-only renames on Windows and a meaningless package-name distinction on PyPI. Waypoint is the primary symbol. Its rays and stem echo the capital Y. The previous Axis assets are in the design archive.

## D013. Validate units at the calculation boundary

**Chosen.** Use Pint 0.25.3 to check dimensions and convert the new module's
quantities to declared SI units. The result passport exposes ordinary values and
unit strings. The original `stage1_math_engine.py` remains the exact SymPy
polynomial checker.

**Options.** Use Pint, use Astropy units, or extend the legacy unit table.

**Reason.** Pint supports Python 3.11, runs locally, and handles scale changes
between compatible units. The Windows Python 3.11 Astropy wheel is 6.3 MB and
requires additional astronomy components. Pint's platform-neutral wheel is
307.5 kB before dependencies. Both packages use BSD-3-Clause licensing.

The original engine already interprets its fixed unit vocabulary in SI and stores
dimensions as integer powers of kg, m and s. Those powers map directly to Pint's
mass, length and time dimensions. Its dimensionless `1` and `rad` labels remain
valid under the legacy contract. The new module additionally checks contexts
such as eccentricity, which is a ratio and accepts dimensionless or percent
input. There is no implicit handoff between the two engines. A legacy numeric
value can cross the API only with its declared unit.
[Pint wheel](https://pypi.org/project/Pint/0.25.3/) ·
[Pint metadata](https://github.com/hgrecco/pint/blob/0.25.3/pyproject.toml) ·
[Astropy wheel](https://pypi.org/project/astropy/7.1.1/).

## D014. Use named and sourced reference constants

**Chosen.** Keep the following values in one versioned constants registry.
References in test cases use these same values.

| Constant | Selected value | Source and year | Time scale | Reason |
| --- | --- | --- | --- | --- |
| Earth GM | 398 600 435 507 000 m³/s² | [JPL DE440 Earth row](https://ssd.jpl.nasa.gov/astro_par.html#planetary-masses), Park et al., 2021 | TDB-compatible DE440 parameter, [paper §2.3](https://ssd.jpl.nasa.gov/doc/Park.2021.AJ.DE440.pdf) | The table identifies Earth separately from the Moon and documents the ephemeris revision. |
| Earth equatorial radius | 6 378 137 m | [NGA WGS 84](https://earth-info.nga.mil/?action=wgs84&dir=wgs84), NGA.STND.0036 v1.0.0, 2014 | None. Defining ellipsoid length. | The equatorial semimajor axis is explicit and reproducible for surface examples. |
| Standard gravity | 9.80665 m/s² | [3rd CGPM, Declaration 2, p. 70](https://www.bipm.org/en/committees/cg/cgpm/3-1901/resolution-2), 1901 | None. Conventional conversion factor. | Converts specific impulse in seconds to effective exhaust velocity using a defined value. |

**Options.** Use the WGS 84 geocentric GM or the DE440 Earth GM, and use a mean
or equatorial Earth radius.

**Reason.** The reference values each have a clear purpose. The model uses a
central point-mass field. An equatorial ellipsoid radius provides a stated
reference surface when specified. The package neither models terrain nor converts
ephemeris epochs or time scales. The DE440 time-scale convention is retained in
passports using that constant.

## D015. Verify analytic orbits through independent dynamics

**Chosen.** Record the formula, unit contract, assumptions, validity and versioned
source links in the JSON registry before implementation. Verify the energy law and
Hohmann construction against Curtis's printed first edition as well as Weber.
For the period, vis-viva and Hohmann calculations, use a small nondimensional
two-body integrator with a step-refinement check in the result passport. Validate
those paths independently in tests using SciPy's DOP853 integration with crossing
events. Keep SciPy and Hypothesis in the development extra.

**Options.** Verify with a second closed form, ship SciPy at runtime, or keep a
small runtime numerical check and a separately implemented test oracle.

**Reason.** Orbit integration checks the motion against Newtonian acceleration.
For Hohmann, comparison includes arrival at the opposite target radius after
half of the transfer ellipse. Test oracles never read candidate output as an
expected value. A runtime check that cannot converge within its stated budget is
reported as unverified. Model input errors have explicit causes. SciPy and
Hypothesis are installed separately for testing.
[SciPy license](https://raw.githubusercontent.com/scipy/scipy/v1.16.3/LICENSE.txt) ·
[Hypothesis license](https://raw.githubusercontent.com/HypothesisWorks/hypothesis/hypothesis-python-6.131.9/LICENSE.txt).
