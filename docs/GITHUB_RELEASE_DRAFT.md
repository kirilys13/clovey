# GitHub publication copy

## Repository description

Offline orbital mechanics calculator with sources, assumptions, and verification status.

## Topics

- `orbital-mechanics`
- `astrodynamics`
- `aerospace`
- `python`
- `pyside6`
- `desktop-app`
- `scientific-computing`

## Release title

cloveY v0.1.0-alpha

## Release notes

**Early alpha · source code only**

cloveY is an offline orbital mechanics calculator for education and preliminary
estimates. Use the source archive or clone the repository and follow the README
to run it with Python. Do not use cloveY for flight or other safety-critical
decisions.

This alpha includes six calculations, an English and Russian Windows desktop
interface, local calculation history and Markdown exports. The result passport
shows the formula, sources, assumptions, units and verification status.

All six formulas have cited sources and automated coverage with independent
numerical tests and published worked examples. They have not been reviewed by
a professional physicist.

### Still unverified

- **Individual calculations outside the runtime check budget.** Orbital checks
  can remain unverified above eccentricity 0.85 or when step refinement fails.
  Rocket calculations can remain unverified if mass quadrature cannot resolve
  or converge. A disabled or out-of-range check, or a disagreement, can also
  leave the result unverified.
- **Hosted GitHub Actions.** The first hosted Windows, Linux and macOS workflow
  run is still pending.
- **Full AI generation.** The pure Python grammar converter was checked
  separately. CUDA inference and generation performance remain unverified.
  The local CUDA wheel could not load its native DLL.
- **Windows Narrator and clean-machine deployment.** Narrator speech and
  installation on an x64 Windows machine without the build environment
  remain unverified.

[Verification register for this release](https://github.com/kirilys13/clovey/blob/v0.1.0-alpha/docs/VERIFICATION.md#unverified).
