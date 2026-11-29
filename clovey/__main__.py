"""Launch the optional cloveY desktop application."""

from __future__ import annotations

import sys


def main() -> int:
    try:
        from clovey.desktop import run
    except ModuleNotFoundError as error:
        if error.name == "PySide6":
            print('Install the desktop extra with python -m pip install -e ".[desktop]".')
            return 1
        raise
    return run()


if __name__ == "__main__":
    sys.exit(main())
