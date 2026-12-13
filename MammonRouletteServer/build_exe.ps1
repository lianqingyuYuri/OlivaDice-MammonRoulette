# -*- encoding: utf-8 -*-
$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$BuildVenv = Join-Path $Root ".build-venv"
$BasePython = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $BasePython)) {
    $BasePython = "python"
}
$Python = Join-Path $BuildVenv "Scripts\python.exe"
$PyInstaller = Join-Path $BuildVenv "Scripts\pyinstaller.exe"

if (-not (Test-Path -LiteralPath $Python)) {
    Write-Host "[build] creating build venv: $BuildVenv"
    & $BasePython -m venv $BuildVenv
}

& $Python -c "import flask, torch, numpy, PyInstaller" 2>$null
$DependenciesReady = $LASTEXITCODE -eq 0
if (-not $DependenciesReady) {
    Write-Host "[build] installing minimal dependencies"
    & $Python -m pip install flask torch numpy pyinstaller pyinstaller-hooks-contrib
} else {
    Write-Host "[build] dependencies already available"
}

Write-Host "[build] running pyinstaller"
& $PyInstaller --noconfirm --clean --onefile --console `
    --name MammonRouletteServer `
    --paths (Join-Path $Root "MammonRouletteServer") `
    (Join-Path $Root "MammonRouletteServer\server.py")

Write-Host "[build] done: $Root\dist\MammonRouletteServer.exe"
