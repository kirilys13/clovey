param(
    [string]$Python = "python",
    [string]$MakeNsis = "makensis"
)

$ErrorActionPreference = "Stop"
$projectRoot = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "..")).Path

Push-Location -LiteralPath $projectRoot
try {
    & $Python -c "import platform, sys; sys.exit(0 if sys.platform == 'win32' and platform.machine().upper() in ('AMD64', 'X86_64') else 1)"
    if ($LASTEXITCODE -ne 0) { throw "Build with x64 Python on Windows." }

    & $Python -c "import runpy; runpy.run_path('packaging/windows_assets.py', run_name='__main__')"
    if ($LASTEXITCODE -ne 0) { throw "Could not prepare Windows assets." }
    & $Python -m PyInstaller --noconfirm --distpath dist --workpath build/windows/pyinstaller packaging/clovey.spec
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed." }

    $appDir = Join-Path $projectRoot "dist\clovey"
    $appIcon = Join-Path $projectRoot "build\windows\waypoint.ico"
    $setupPath = Join-Path $projectRoot "dist\clovey-setup-x64.exe"
    & $MakeNsis "/DAPP_DIR=$appDir" "/DAPP_ICON=$appIcon" "/DOUTPUT=$setupPath" "$PSScriptRoot\installer.nsi"
    if ($LASTEXITCODE -ne 0) { throw "NSIS failed." }
    Write-Output $setupPath
}
finally {
    Pop-Location
}
