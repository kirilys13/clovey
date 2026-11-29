# Qt and Qt for Python notices

The cloveY desktop bundle includes Qt Base, Qt SVG, the Russian Qt Base
translation, PySide6 Essentials and Shiboken6 version 6.11.2. The Qt
components are provided under GNU LGPL version 3.
The accompanying notice directory contains LGPLv3, GPLv3 and Qt third-party
attributions. cloveY is covered by the Apache License 2.0.

The corresponding unmodified sources are available at:

- [Qt Base 6.11.2](https://download.qt.io/archive/qt/6.11/6.11.2/submodules/qtbase-everywhere-src-6.11.2.tar.xz)
- [Qt SVG 6.11.2](https://download.qt.io/archive/qt/6.11/6.11.2/submodules/qtsvg-everywhere-src-6.11.2.tar.xz)
- [Qt Translations 6.11.2](https://github.com/qt/qttranslations/tree/v6.11.2)
- [PySide6 and Shiboken6 6.11.2](https://github.com/pyside/pyside-setup/tree/v6.11.2)

The installed program loads Qt DLLs, Qt plug-ins and Python bindings from the
`_internal\PySide6` and `_internal\shiboken6` directories. Put ABI-compatible
replacements at the same paths while cloveY is closed, then start the
application normally. The distribution permits modification and reverse
engineering for debugging changes to these libraries as provided by LGPLv3.
