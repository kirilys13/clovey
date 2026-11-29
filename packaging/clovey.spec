# PyInstaller uses these globals from its spec-file execution environment.
from pathlib import Path

root = Path(SPECPATH).parent
package = root / "clovey"
windows_build = root / "build" / "windows"

analysis = Analysis(
    [str(package / "__main__.py")],
    pathex=[str(root)],
    datas=[
        (str(package / "formulas.json"), "clovey"),
        (str(package / "constants.json"), "clovey"),
        (str(package / "desktop_assets"), "clovey/desktop_assets"),
    ],
    excludes=[
        "IPython", "PySide6.QtNetwork", "matplotlib", "numpy", "pandas", "pytest",
        "scipy", "sympy", "tkinter",
    ],
    module_collection_mode={"PySide6": "py", "shiboken6": "py"},
)


def required(item):
    path = item[0].replace("\\", "/")
    if "/plugins/" in path and path.startswith("PySide6/"):
        return path.endswith(("/qwindows.dll", "/qsvg.dll"))
    # The raster QWidget interface does not use the optional software OpenGL renderer.
    if path.endswith("/opengl32sw.dll"):
        return False
    return (
        "/translations/" not in path
        or not path.startswith("PySide6/")
        or path.endswith("/qtbase_ru.qm")
    )


analysis.binaries = [item for item in analysis.binaries if required(item)]
analysis.datas = [item for item in analysis.datas if required(item)]
archive = PYZ(analysis.pure)
program = EXE(
    archive,
    analysis.scripts,
    [],
    exclude_binaries=True,
    name="clovey",
    console=False,
    icon=str(windows_build / "waypoint.ico"),
    upx=False,
)
bundle = COLLECT(
    program,
    analysis.binaries,
    analysis.datas + [(f"licenses/{path.name}", str(path), "DATA")
                      for path in (windows_build / "licenses").iterdir() if path.is_file()],
    name="clovey",
    upx=False,
)
