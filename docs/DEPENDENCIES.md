# Dependencies and licenses

The runtime requirements are in `requirements.txt`.
`pyproject.toml` pins the added build and development tools. This list covers direct
dependencies. Installations resolve their own transitive dependencies and retain
the notices supplied by their distributions. The preview includes an openly
licensed font and its notice. Dependency DLLs, wheels and model weights are
installed separately.

| Dependency | Checked version | License | Purpose and evidence |
| --- | --- | --- | --- |
| NumPy | 2.2.5 and 2.5.5 | BSD-3-Clause for NumPy itself | FFT and complex arrays. [Source license for 2.2.5](https://github.com/numpy/numpy/blob/v2.2.5/LICENSE.txt) and [distribution metadata for 2.5.5](https://pypi.org/project/numpy/2.5.5/). Binary distributions have additional bundled notices. |
| SymPy | 1.13.3 and 1.14.0 | BSD-3-Clause | Exact rational and polynomial algebra. [Upstream source license](https://github.com/sympy/sympy/blob/sympy-1.14.0/LICENSE). |
| jsonschema | 4.26.0 | MIT | Validate user models against JSON Schema. [Upstream release](https://pypi.org/project/jsonschema/4.26.0/). |
| psutil | 7.0.0 and 7.2.2 | BSD-3-Clause | Local memory readings in the inherited prototype. [Source license for 7.0.0](https://github.com/giampaolo/psutil/blob/release-7.0.0/LICENSE) and [for 7.2.2](https://github.com/giampaolo/psutil/blob/release-7.2.2/LICENSE). |
| nvidia-ml-py | 13.615.71 | BSD-3-Clause | Python binding for the separately installed NVIDIA driver. The wheel source header has the three BSD conditions. [NVIDIA release](https://pypi.org/project/nvidia-ml-py/13.615.71/). |
| llama-cpp-python | 0.3.37 | MIT | Optional prototype converter and local backend. Python converter exercised separately. [Upstream release](https://pypi.org/project/llama-cpp-python/0.3.37/). |
| setuptools | 80.9.0 | MIT | Build and install clovey. [Upstream release](https://pypi.org/project/setuptools/80.9.0/). |
| pytest | 9.0.2 | MIT | Run regression tests. [Upstream source license](https://github.com/pytest-dev/pytest/blob/9.0.2/LICENSE). |
| Ruff | 0.15.4 | MIT | Lint and format Python. Verified in the release wheel license. [Upstream release](https://pypi.org/project/ruff/0.15.4/). |
| mypy | 1.19.1 | MIT | Check Python types. [Upstream source license](https://github.com/python/mypy/blob/v1.19.1/LICENSE). |
| actions/checkout | 6.0.3 | MIT | Check out source in GitHub Actions. [Upstream source license](https://github.com/actions/checkout/blob/v6.0.3/LICENSE). |
| actions/setup-python | 6.3.0 | MIT | Select the Python version in GitHub Actions. [Upstream source license](https://github.com/actions/setup-python/blob/v6.3.0/LICENSE). |
| Inter Variable | 4.1 | SIL OFL 1.1 | Offline typography for the design preview. The original WOFF2 is redistributed with its [copyright and license](../design/fonts/OFL-Inter.txt). [Upstream release](https://github.com/rsms/inter/releases/tag/v4.1) and [font source](https://github.com/rsms/inter/tree/v4.1/docs/font-files). |
| Pint | 0.25.3 | BSD-3-Clause | Runtime unit conversion and compatibility checks for the calculation library. [Upstream license](https://github.com/hgrecco/pint/blob/0.25.3/LICENSE). |
| SciPy | 1.16.3 | BSD-3-Clause for SciPy itself | Development only. Independent integration, root finding and quadrature in tests. [Upstream license](https://raw.githubusercontent.com/scipy/scipy/v1.16.3/LICENSE.txt). Wheels have separate bundled notices. |
| Hypothesis | 6.131.9 | MPL-2.0 | Development only. Property tests over varied physical inputs. Installed as a separate distribution. [Upstream license](https://raw.githubusercontent.com/HypothesisWorks/hypothesis/hypothesis-python-6.131.9/LICENSE.txt). |

The listed MIT and BSD project licenses permit open redistribution subject to their
notice conditions. Check component notices again when producing any bundled desktop
distribution. GitHub Actions refers to the separately hosted workflow environment.
The bundled Inter font remains under OFL 1.1. Retain its notice and license with
any future distribution that includes the font.

The checked Pint environment used flexcache 0.3 and flexparser 0.4
(BSD-3-Clause), platformdirs 4.14.9 (MIT), and typing-extensions 4.16.0
(PSF-2.0). Hypothesis also installed sortedcontainers 2.4.0 (Apache-2.0) and used
the existing attrs 26.1.0 (MIT). Versions and license notices were checked in
the installed distributions.

Local verification also used [build 1.3.0](https://pypi.org/project/build/1.3.0/)
and [actionlint 1.7.12](https://github.com/rhysd/actionlint/blob/v1.7.12/LICENSE.txt),
both MIT. They were used to inspect distribution contents and validate the workflow.

## Desktop and Windows packaging

Primary license terms checked on 2026-11-29.

| Component | License and distribution decision |
| --- | --- |
| PySide6 Essentials and Shiboken6 6.11.2, Qt Core, GUI, Widgets and SVG | LGPL-3.0 open-source option for the bundle. Keep the Qt libraries and bindings replaceable, include notices and license texts, provide access to the matching sources, and allow debugging modified libraries under LGPLv3 §4. [Qt for Python licenses](https://doc.qt.io/qtforpython-6/licenses.html), [Qt LGPLv3 terms](https://doc.qt.io/qt-6/lgpl.html), [package contents](https://doc.qt.io/qtforpython-6/package_details.html) |
| Tcl/Tk, evaluated | Permissive Tcl/Tk license. Redistribution retains the original notices and terms. [Tcl/Tk license](https://www.tcl-lang.org/software/tcltk/license.html) |
| pywebview, evaluated | BSD-3-Clause for pywebview. WebView2 has separate Microsoft runtime terms. A local bridge can serve inline content with the HTTP server disabled. [pywebview license](https://raw.githubusercontent.com/r0x0r/pywebview/master/LICENSE), [architecture](https://pywebview.flowrl.com/guide/architecture.html), [Microsoft runtime distribution](https://learn.microsoft.com/en-us/microsoft-edge/webview2/concepts/distribution) |
| PyInstaller 6.22.3 | Build only. GPL-2.0 with a bootloader distribution exception and Apache-2.0 for certain files. The generated program can retain its own license, subject to its bundled dependencies. [PyInstaller license](https://pyinstaller.org/en/stable/license.html), [bundle modes](https://pyinstaller.org/en/stable/operating-mode.html) |
| NSIS 3.13 | Build only. The main code uses the zlib/libpng license, with other licenses for compression modules and selected plug-ins. The upstream terms permit redistribution of generated installers. [NSIS license](https://nsis.sourceforge.io/License) |
| Qt Base Russian translation 6.11.2 | LGPL-3.0 option under the upstream module rule. The Windows bundle carries the corresponding source link and the translation notice. [Qt Translations 6.11.2](https://github.com/qt/qttranslations/tree/v6.11.2) |
| Inter Variable 4.1 | SIL OFL 1.1. The desktop packages the upstream TTF with its font notice. [Inter 4.1 release](https://github.com/rsms/inter/releases/tag/v4.1) |

The installer carries library and font notices. Qt exposes an accessibility tree
on Windows. Narrator behavior is a separate runtime check.
[Qt Widgets accessibility](https://doc.qt.io/qt-6/accessible-qwidget.html).
