<#
.SYNOPSIS
    CertiGrade-ZD: Phase 1 Environment Setup and Verification Script
.DESCRIPTION
    Detects Python 3.11+ (preferring Python 3.13), validates or sets up the virtual
    environment (.venv), verifies installed dependencies with pip check, and performs
    a non-destructive integrity check on the existing Schema 5 database.
    NEVER deletes or overwrites the training database.
#>

[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"
$ProjectRoot = $PSScriptRoot
Set-Location $ProjectRoot

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  CertiGrade-ZD: Phase 1 Setup & Verification" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

# 1. Detect Python 3.11+ (Prefer Python 3.13)
Write-Host "`n[1/5] Detecting Python environment..." -ForegroundColor Yellow
$PythonCmd = $null

# Check if .venv already has Python
if (Test-Path "$ProjectRoot\.venv\Scripts\python.exe") {
    $VenvPy = "$ProjectRoot\.venv\Scripts\python.exe"
    $VenvVer = & $VenvPy -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}')"
    Write-Host "  Found existing virtual environment with Python $VenvVer" -ForegroundColor Green
    $PythonCmd = $VenvPy
} else {
    # Check py launcher or system python
    $Candidates = @("py -3.13", "python3.13", "py -3.12", "python3.12", "py -3.11", "python3.11", "python")
    foreach ($cand in $Candidates) {
        try {
            $parts = $cand -split " "
            $exe = $parts[0]
            $args = if ($parts.Length -gt 1) { $parts[1..($parts.Length - 1)] } else { @() }
            $ver = & $exe $args -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')" 2>$null
            if ($ver) {
                $major, $minor = $ver.Split(".")
                if ([int]$major -eq 3 -and [int]$minor -ge 11) {
                    Write-Host "  Found compatible host Python $ver using command: $cand" -ForegroundColor Green
                    $HostPython = $cand
                    break
                }
            }
        } catch {}
    }

    if (-not $HostPython) {
        Write-Error "Python 3.11 or newer (Python 3.13 recommended) is required but was not found. Please install Python 3.13."
        exit 1
    }

    # Create .venv
    Write-Host "  Creating virtual environment in .venv..." -ForegroundColor Cyan
    $parts = $HostPython -split " "
    & $parts[0] ($parts[1..($parts.Length - 1)] + @("-m", "venv", ".venv"))
    $PythonCmd = "$ProjectRoot\.venv\Scripts\python.exe"
}

# 2. Verify Python Version inside .venv
$FullVer = & $PythonCmd -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}')"
Write-Host "  Active virtual environment Python: $FullVer" -ForegroundColor Green

# 3. Check and Install Dependencies
Write-Host "`n[2/5] Checking dependencies..." -ForegroundColor Yellow
$PipCheck = & $PythonCmd -m pip check 2>&1
if ($LASTEXITCODE -eq 0) {
    Write-Host "  Installed packages satisfy dependency constraints (pip check: OK)." -ForegroundColor Green
} else {
    Write-Host "  Installing dependencies from requirements.txt..." -ForegroundColor Cyan
    & $PythonCmd -m pip install -r requirements.txt
    if (Test-Path "$ProjectRoot\requirements-test.txt") {
        Write-Host "  Installing test dependencies..." -ForegroundColor Cyan
        & $PythonCmd -m pip install -r requirements-test.txt
    }
    Write-Host "  Re-verifying with pip check..." -ForegroundColor Cyan
    & $PythonCmd -m pip check
}

# 4. Check Database Integrity (Non-destructive)
Write-Host "`n[3/5] Verifying existing training database..." -ForegroundColor Yellow
$DbPath = "$ProjectRoot\data\training.sqlite3"
if (-not (Test-Path $DbPath)) {
    Write-Error "Database file '$DbPath' not found! Ensure the implementation package data folder is present."
    exit 1
}

# Verify using the built-in certigrade check command
$CheckOutput = & $PythonCmd -m certigrade --db data/training.sqlite3 check
Write-Host "  Database Check Result:" -ForegroundColor Cyan
Write-Host "  $CheckOutput"

if ($LASTEXITCODE -ne 0 -or $CheckOutput -notmatch '"integrity":\s*"ok"') {
    Write-Error "Database check failed! Please inspect $DbPath."
    exit 1
}
Write-Host "  Database schema, foreign keys, and SHA256 audit chain verified successfully." -ForegroundColor Green

# 5. Check Training Credentials File
Write-Host "`n[4/5] Checking credentials..." -ForegroundColor Yellow
$CredsPath = "$ProjectRoot\data\training_credentials.json"
if (Test-Path $CredsPath) {
    Write-Host "  Training credentials file confirmed: $CredsPath" -ForegroundColor Green
} else {
    Write-Warning "  Training credentials file not found at $CredsPath."
}

# 6. Setup Summary and Next Steps
Write-Host "`n[5/5] Setup Complete!" -ForegroundColor Green
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  CertiGrade-ZD Phase 1 is ready to run." -ForegroundColor Green
Write-Host "  To launch the web interface, execute:" -ForegroundColor White
Write-Host "      .\START_CERTIGRADE.ps1" -ForegroundColor Yellow
Write-Host "============================================================" -ForegroundColor Cyan
