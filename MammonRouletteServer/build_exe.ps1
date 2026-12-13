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
    if ($LASTEXITCODE -ne 0) {
        throw "Failed to create build environment (exit code: $LASTEXITCODE)"
    }
}

# Windows PowerShell 5 会把原生程序的 stderr 包装成 ErrorRecord。
# 依赖未安装时 Python 会输出 traceback，若保持 Stop，脚本会在读取
# $LASTEXITCODE 前终止，无法进入下方的安装分支。
$PreviousErrorActionPreference = $ErrorActionPreference
$ErrorActionPreference = "Continue"
& $Python -c "import flask, torch, numpy, PyInstaller" 2>$null
$DependenciesReady = $LASTEXITCODE -eq 0
$ErrorActionPreference = $PreviousErrorActionPreference
if (-not $DependenciesReady) {
    # 兼容已存在但未包含 pip 的构建环境。
    $PreviousErrorActionPreference = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    & $Python -m pip --version 2>$null
    $PipReady = $LASTEXITCODE -eq 0
    $ErrorActionPreference = $PreviousErrorActionPreference
    if (-not $PipReady) {
        Write-Host "[build] bootstrapping pip"
        & $Python -m ensurepip --upgrade
        if ($LASTEXITCODE -ne 0) {
            throw "Failed to bootstrap pip in build environment (exit code: $LASTEXITCODE)"
        }
    }
    Write-Host "[build] installing minimal dependencies"
    & $Python -m pip install flask torch numpy pyinstaller pyinstaller-hooks-contrib
    if ($LASTEXITCODE -ne 0) {
        throw "Failed to install build dependencies (exit code: $LASTEXITCODE)"
    }
} else {
    Write-Host "[build] dependencies already available"
}

Write-Host "[build] running pyinstaller"
& $PyInstaller --noconfirm --clean --onefile --console `
    --name MammonRouletteServer `
    --paths (Join-Path $Root "MammonRouletteServer") `
    (Join-Path $Root "MammonRouletteServer\server.py")
if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller build failed (exit code: $LASTEXITCODE)"
}

Write-Host "[build] done: $Root\dist\MammonRouletteServer.exe"
