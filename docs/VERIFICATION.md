# Verification register

## Unverified

- **Individual results outside the runtime check budget.** Orbital verification
  reports `unverified` above eccentricity 0.85 or when step refinement fails.
  Rocket checks report `unverified` when the mass quadrature cannot resolve or
  converge for the given ratio. A check disabled by the caller or outside
  numerical range also reports `unverified`. A completed disagreement has
  check status `failed` and passport status `unverified`.
- **Hosted CI.** This repository is local and has no GitHub remote. A hosted run
  is needed to verify the Windows, Linux and macOS matrix.
- **Full AI generation.** The pure Python converter is verified separately.
  The existing CUDA inference workflow and generation performance are pending a
  separate AI-stage validation. The local CUDA wheel could not load its native DLL.
- **Narrator speech and clean-machine deployment.** Windows Narrator audio
  has not been evaluated. A Windows x64 machine without the build environment
  should also be used for a separate installation check.

## Stage 2 formulas

The [formula registry](../clovey/formulas.json) records versioned citations,
access dates, dimensions, assumptions and applicability. The
[constants registry](../clovey/constants.json) records DE440 Earth GM, the
WGS 84 equatorial radius and the CGPM conventional gravity. Tests use the same
named constants as the calculator. The SciPy checks below use independently
computed oracles. The published worked examples are checked separately.

| Formula | Source | Independent evidence | Status | Date |
| --- | --- | --- | --- | --- |
| Rocket equation | [NASA Glenn, Ideal Rocket Equation](https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/ideal-rocket-equation/) and Weber, Impulsive Maneuvers | SciPy adaptive quadrature of momentum balance, both input forms, equal masses and mass-scale invariance | verified | 2026-11-29 |
| Circular speed | [Weber, Circular Orbits, Eq. 131](https://orbital-mechanics.space/the-orbit-equation/circular-orbits/) | DOP853 numerical shooting to the opposite point on the same circle, plus radius scaling and unit conversion | verified | 2026-11-29 |
| Escape speed | [Weber, Parabolic Trajectories, Eqs. 154–155](https://orbital-mechanics.space/the-orbit-equation/parabolic-trajectories/) | SciPy adaptive quadrature of gravitational work to infinity from the reference surface | verified | 2026-11-29 |
| Vis-viva | [Weber, Eq. 95](https://orbital-mechanics.space/constants-of-orbital-motion/energy-is-conserved-in-orbital-motion/) and Eq. 144. Curtis, 1st ed., §§2.5 and 2.7, pp. 50–51 and 59 | Measured speed and specific energy at an integrated apsis. DOP853 shooting uses Newtonian acceleration. The printed energy-law and ellipse equations were consulted | cross-checked | 2026-11-29 |
| Orbital period | [Weber, Elliptical Orbits, Eq. 148](https://orbital-mechanics.space/the-orbit-equation/elliptical-orbits/#period) | DOP853 event for a full revolution, scale behavior and rejection of unbound or surface-crossing orbits | verified | 2026-11-29 |
| Hohmann transfer | [Weber, Eqs. 328–334](https://orbital-mechanics.space/orbital-maneuvers/hohmann-transfer/). Curtis, 1st ed., §6.3, pp. 257–258, and Eq. 2.73 | Independent numerical shooting and DOP853 crossings for outward and inward examples. Arrival radius, both impulses, total and half the independently integrated period agree. The printed construction was consulted | cross-checked | 2026-11-29 |

### Published numbers

Verified on 2026-11-29 in [test_orbital_references.py](../tests/test_orbital_references.py).
Curtis page numbers refer to the printed first edition of *Orbital Mechanics for
Engineering Students*. Absolute tolerances allow for published rounding and,
where stated, differences between Earth conventions.

| Formula | Published worked example | Expected answer and absolute tolerance |
| --- | --- | --- |
| Rocket equation | OpenStax, *College Physics*, [§8.7, Eqs. 8.80–8.82](https://openstax.org/books/college-physics/pages/8-7-introduction-to-rocket-propulsion). Used the example in reverse, with its rounded 88:1 ratio and 2.5 km/s exhaust velocity | 11,200 ± 15 m/s |
| Circular speed | [Curtis](https://www.hlevkin.com/hlevkin/90MathPhysBioBooks/Mechanics/Curtis_OrbitamMechForEngineeringStudents.pdf), Example 2.3, pp. 53–54, and Example 6.3(a), p. 265 | 3075 and 7546 m/s at radii 42,164 and 7000 km, respectively, ± 0.6 m/s |
| Escape speed | OpenStax, *University Physics* Vol. 1, [§13.3, Example 13.7](https://openstax.org/books/university-physics-volume-1/pages/13-3-gravitational-potential-energy-and-total-energy), Earth case | 11,200 ± 50 m/s |
| Vis-viva | Curtis, Example 2.5(a), (c), (e), pp. 61–62 | 9700 and 2425 m/s at the two apsides, ± 2 m/s |
| Orbital period | Curtis, Example 2.5(c), (f), pp. 61–62 | 21,950 ± 10 s |
| Hohmann transfer | Curtis, Example 6.3(k)–(l), pp. 265–268, ordinary two-impulse transfer | 2786.8, 1259.5 and 4046.3 m/s for departure, arrival and total, ± 0.6 m/s. Flight time 65,942 ± 2 s |

The [ESA Bulletin 119](https://www.esa.int/esapub/bulletin/bulletin119/bul119_chap8.pdf)
GEO radius of 42,164 km gives the [USNO sidereal day](https://aa.usno.navy.mil/data/siderealtime)
of approximately 23 h 56 min 4 s within 1 s. Changing the radius by ± 1 km
brackets that period. The equatorial-surface escape speed agrees with the
[NASA Earth Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/earthfact.html)
11,186 m/s within 10 m/s. The difference between the NASA bulk value and the
calculator's equatorial reference is included in this tolerance. The circular
400 km period falls within the published [NASA ISS range](https://science.nasa.gov/earth/earth-observatory/human-spaceflight-factsheet/)
of 91–93 minutes. The ISS range is an approximate reference across flown altitudes.

The Earth-only GM in [JPL DE440 Table 2, p. 5](https://ssd.jpl.nasa.gov/doc/Park.2021.AJ.DE440.pdf#page=5)
is 398600.435507 km³/s², exactly 398600435507000 m³/s² after conversion. The
[NGA WGS 84 defining parameters](https://earth-info.nga.mil/index.php?action=wgs84&dir=wgs84)
and NGA.STND.0036 v1.0.0 (2014), Table 3.1, give the equatorial semimajor axis as
6378137.0 m. Both values match `constants.json`. The test suite also asserts both
values exactly.

The runtime orbital check uses an independent angular-momentum initial state
and a nondimensional RK4 integrator. It halves the step and compares the two
crossings before reporting agreement. Passports record the measured quantities
and their absolute tolerances. Tests use adaptive DOP853 with an independent
departure-speed search. Hypothesis also exercises scale and symmetry properties.

The interactive circular-speed result uses a radial force-balance consistency
check and reports `cross-checked`. The ratio is calculated using the same
speed relationship. Formula-level evidence separately names
`tests/test_orbital_module.py::test_circular_speed_against_periodic_shooting`
and `tests/test_orbital_references.py::test_circular_speed_curtis_worked_examples`.
Those tests cover reference cases. A zero-distance Hohmann transfer likewise
uses a boundary consistency check. Passports label independent numerical
checks when a second numerical method is used for the current inputs.

On 2026-11-29, Windows with Python 3.13.2 passed 148 tests with one optional
converter skip, and all 149 tests with the converter available. Ruff, mypy,
design asset checks and actionlint passed. The source archive and wheel built
under the technical name `clovey`. The installed wheel ran the README orbit
example and a legacy solver case with SciPy and Hypothesis imports blocked.

## Stage 0 engineering checks

| Item | Source or expected behavior | Evidence | Status | Date |
| --- | --- | --- | --- | --- |
| Exact equations, dimensions and supplied conservation equalities | Synthetic linear, quadratic, complex and dimensional cases; answers derived in the tests | `tests/test_math_engine.py` checks exact answers and zero residuals, dimensions and failure diagnoses | cross-checked | 2026-11-28 |
| Division by an identically zero polynomial | Arithmetic requires an undefined-expression diagnosis | All four regression cases already passed on SymPy 1.13.3 and 1.14.0. Both report total degree zero for `Poly(0, x, domain=QQ_I)` | verified | 2026-11-28 |
| Zero and negative powers of a zero polynomial | Undefined in the project arithmetic contract | Six cases originally returned `unsupported_model`; all now report `undefined_expression` | verified | 2026-11-28 |
| Symbolic `x**0` and zero residuals | A symbolic zero power needs a known nonzero base; zero residuals impose no equation on unknowns | Original behavior reproduced as intended and recorded in regression tests | verified | 2026-11-28 |
| Limits of 240 expression characters and 24 declared-value characters | Existing schema contract; [upstream llama-cpp-python converter](https://github.com/abetlen/llama-cpp-python/blob/main/llama_cpp/llama_grammar.py) | The installed 0.3.37 converter generated identical grammars with and without `maxLength` when `pattern` was present. The new patterns accept the maximum and reject the next character. The optional test converts both bounded fields and the full schema | verified | 2026-11-28 |
| Text syntax agreement | The schema allows ASCII decimal characters and spaces within expressions | A tab previously passed the private expression parser and failed schema validation. The schema also accepted a final line feed. Focused regressions now exercise both boundaries | verified | 2026-11-28 |
| Unexpected solver failure | `solve_model` exposes `ModelError` diagnostics | Injecting a `RuntimeError` from SymPy originally escaped the public API; it is now diagnosed as `unverified` with the cause preserved | verified | 2026-11-28 |
| Orchestration through the ordinary entry point | Inherited `run_query` contract | Stub translator covers success, corrections, contradiction and unavailable translator; tests exercise the real CPU solver | verified | 2026-11-28 |
| WDDM probe and adapter selection | [Microsoft query API](https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/d3dkmthk/nf-d3dkmthk-d3dkmtqueryvideomemoryinfo) and [CUDA PCI bus lookup](https://docs.nvidia.com/cuda/archive/12.6.2/cuda-driver-api/group__CUDA__MEM.html) | CLI tests use a substitute adapter call. On a Windows GTX 1660, independently requested allocation of 16,777,216 bytes matched the increase from 69,206,016 to 85,983,232 bytes. Usage returned to zero after context destruction | cross-checked | 2026-11-28 |
| Installation and local CI workflow | Commands documented in the README and workflow file | Clean Windows install, README solver example, CPU suite, Ruff, mypy, distribution builds and actionlint | verified | 2026-11-28 |

## Stage 1 design checks

| Item | Source or expected behavior | Evidence | Status | Date |
| --- | --- | --- | --- | --- |
| Project name | Owner's lowercase spelling and public registry responses | Rename commit `5ad3993` is a direct descendant of Stage 0. Public checks and scope are recorded in [OPEN_QUESTIONS.md](OPEN_QUESTIONS.md#name-availability) | verified | 2026-11-28 |
| Both palettes | [WCAG 2.2 text contrast](https://www.w3.org/TR/WCAG22/#contrast-minimum) and [non-text contrast](https://www.w3.org/TR/WCAG22/#non-text-contrast) | The design script computes sRGB relative luminance. Text minima are 6.38:1 dark and 5.41:1 light. Control minima are 3.64:1 dark and 3.78:1 light. The threshold comparisons use unrounded ratios | verified | 2026-11-28 |
| Original SVG concepts | Both colorways and monochrome on both backgrounds at 16 × 16 and 512 × 512 | Edge rendered all 12 SVGs at both sizes. The owner found Saddle too dense at 16 px. The original assets are preserved in the [archive](../design/archive/) | cross-checked | 2026-11-28 |
| Isometric i concepts | A separate dot, visible stem and three projected directions at 16 × 16 and 512 × 512 | Edge produced 24 rasters from 12 SVGs. The 16 px checks confirmed a visible dot and stem with a transparent row between them. Both background treatments and both scales were inspected. The preview retained the existing warped grid | cross-checked | 2026-11-28 |
| Offline preview and motion | [W3C reduced-motion technique](https://www.w3.org/WAI/WCAG22/Techniques/css/C39) and [brand guide](BRAND.md) | Local font and assets loaded without HTTP requests. Keyboard toggle started and stopped the pulse. Emulated system reduced motion overrode the checked setting. Layout fit at 1440, 390 and 320 pixels | verified | 2026-11-28 |
| Stage 0 compatibility | Existing CPU tests and CI commands | 116 passed with one optional converter skip in the regular environment. All 117 passed with the converter available. Ruff, mypy, design asset check and actionlint passed locally | verified | 2026-11-28 |
| Renamed Python distribution | Distribution metadata declares `clovey` | Built a wheel and source archive under the new name. Installed the wheel offline and solved a model from outside the source tree. The source archive includes all 12 SVGs, the preview and the font license | verified | 2026-11-28 |
| cloveY display spelling and Waypoint | Display spelling independent of the technical name `clovey` | Brand changes landed in a separate commit. Four Waypoint SVGs passed both sizes. The darkest preview's Inter wordmark has at least 12.95:1 contrast across its gradient. Archive, local tests and package build checked | verified | 2026-11-28 |

## Stage 3 desktop checks

| Item | Evidence | Status |
| --- | --- | --- |
| Result and passport | Qt integration tests use the live calculation form, export a visibly unverified result, ensure invalid edits remove stale results, and open and clear history. History and export reject a missing verification status. | verified |
| Themes, Waypoint and scaling | The native window loaded the bundled Inter, both impressions of Waypoint and the optional SVG grid. The desktop was rendered in dark and light mode. At 700 × 540 with 200% text, the form used vertical scrolling and kept the passport in view. | verified |
| Contrast | The shared text and control tokens passed the WCAG 2.2 contrast thresholds in `python design/build_assets.py --check`. Minimum text ratios were 6.38:1 dark and 5.41:1 light. The optional grid is static and decorative. | verified |
| Keyboard and screen reader support | Qt integration tests moved focus with Tab, opened the calculation with Space, and submitted with Enter. Windows UI Automation drove the calculation and read the verified status from the accessible name. Narrator speech remains unverified. | cross-checked |
| Offline Windows bundle | PyInstaller and NSIS produced a 21.8 MB installer with separate Qt files and source notices. Installed and removed it in an isolated directory on Windows 10 x64. Windows registered the Start menu shortcut and removed it on uninstall. The installed cloveY window calculated successfully through UI Automation. Inspection of its PID found no TCP or UDP endpoints. | verified |
| Regression checks | Windows Python 3.13.2 passed all 162 tests with the optional converter available. Ruff, mypy, actionlint and the design asset check passed. The Python source archive and wheel also built successfully. | verified |

### Stage 3 review

- Verified the prior Windows temporary-directory failure with a second account.
  Two concurrent runs with restricted Temp created separate directories.
  [Reproduction](OPEN_QUESTIONS.md#resolved-pytest-temporary-directory-on-windows).
- Exercised the four navigation labels at 100%, 125%, 150% and 200%, in English
  and Russian, in both themes. Reviewed all four screens at 150% in each
  combination. The labels have text-based widths and wrap to another row when
  needed.
- Verified language switching preserves the current inputs and calculated
  passport. Checked the collapsed passport, localized evidence, Markdown
  export, and summaries in the saved history.
- The checkbox fill, border and tick combinations meet a minimum contrast of
  3.97:1 in the dark theme and 4.17:1 in the light theme.
- On Windows 10 with Python 3.13.2 and restricted Temp, 164 tests passed and the
  optional converter test skipped. All 165 passed with the converter available.

### Compact windows and localized units

- Screen layout checks cover Home, Calculate, History and About at 1100 × 780
  and 800 × 600, with both languages, both themes and 100%, 125%, 150% and
  200% text. They check scroll ranges and available label and combo-box text
  space. Calculation and History cards stack at 200% in both window sizes.
- The unit display is localized in Russian forms, passports, history and
  Markdown. The test opens a legacy passport with machine-readable units
  and confirms that rendering in either language leaves the database row
  unchanged.
