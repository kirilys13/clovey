"""Prepare the app icon and third-party notices for the Windows installer."""

from __future__ import annotations

import struct
import sys
from importlib.metadata import distribution
from pathlib import Path
from shutil import copy2

from PySide6.QtCore import QBuffer, QIODevice
from PySide6.QtWidgets import QApplication

from clovey.desktop_theme import ASSETS, waypoint

ROOT = Path(__file__).resolve().parents[1]
BUILD_DIR = ROOT / "build" / "windows"
SIZE_OPTIONS = (16, 24, 32, 48, 64, 128, 256)


def write_icon(path: Path) -> None:
    app = QApplication([])
    header = struct.pack("<HHH", 0, 1, len(SIZE_OPTIONS))
    directory = bytearray()
    images = bytearray()
    for size in SIZE_OPTIONS:
        image = QBuffer()
        image.open(QIODevice.OpenModeFlag.WriteOnly)
        if not waypoint("dark", size, tile=True).save(image, "PNG"):
            raise RuntimeError(f"Could not render a {size}-pixel Waypoint icon.")
        pixels = image.data().data()
        byte_size = size % 256
        offset = len(header) + 16 * len(SIZE_OPTIONS) + len(images)
        directory.extend(
            struct.pack("<BBBBHHII", byte_size, byte_size, 0, 0, 1, 32, len(pixels), offset)
        )
        images.extend(pixels)
    path.write_bytes(header + directory + images)
    app.quit()


def write_notices(target: Path) -> None:
    target.mkdir(exist_ok=True)
    for path in (
        ROOT / "LICENSE",
        ROOT / "NOTICE",
        ROOT / "packaging" / "QT-SOURCES.md",
        ROOT / "packaging" / "licenses" / "GPL-3.0.txt",
        ROOT / "packaging" / "licenses" / "LGPL-3.0.txt",
        ROOT / "packaging" / "licenses" / "Qt-Attributions.zip",
        ASSETS / "OFL-Inter.txt",
    ):
        copy2(path, target / path.name)
    python_license = Path(sys.base_prefix) / "LICENSE.txt"
    copy2(python_license, target / "Python-LICENSE.txt")
    for name in ("Pint", "flexcache", "flexparser", "platformdirs", "typing-extensions"):
        package = distribution(name)
        for file in package.files or ():
            if file.name.startswith(("LICENSE", "COPYING")):
                copy2(Path(str(package.locate_file(file))), target / f"{name}-{file.name}")


if __name__ == "__main__":
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    write_icon(BUILD_DIR / "waypoint.ico")
    write_notices(BUILD_DIR / "licenses")
