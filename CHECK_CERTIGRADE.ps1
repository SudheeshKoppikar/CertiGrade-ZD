<#
.SYNOPSIS
    CertiGrade-ZD: Comprehensive Health-Check Script
.DESCRIPTION
    Checks Python environment, dependencies, database schema and integrity,
    web port and GUI availability, and reports worker/LLM status for Phase 1.
#>

[CmdletBinding()]
param(
    [int]$Port = 8090,
    [string]$HostAddress = "127.0.0.1"
)

$ProjectRoot = $PSScriptRoot
Set-Location $ProjectRoot

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  CertiGrade-ZD: System Health Check (Phase 1)" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

$OverallStatus = "HEALTHY"

# 1. Python & Virtual Environment Check
Write-Host "`n[1/7] Python Environment" -ForegroundColor Yellow
$PythonExe = "$ProjectRoot\.venv\Scripts\python.exe"
if (Test-Path $PythonExe) {
    $PyVer = & $PythonExe -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}')"
    Write-Host "  Virtual Environment: .venv (Active)" -ForegroundColor Green
    Write-Host "  Python Version     : $PyVer" -ForegroundColor Green
    if ($PyVer -notlike "3.13*") {
        Write-Warning "  Recommended Python version is 3.13. Current: $PyVer"
    }
} else {
    Write-Host "  Virtual Environment: MISSING (.venv)" -ForegroundColor Red
    $OverallStatus = "UNHEALTHY"
}

# 2. Dependencies Check
Write-Host "`n[2/7] Package Dependencies" -ForegroundColor Yellow
if (Test-Path $PythonExe) {
    $PipCheck = & $PythonExe -m pip check 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Host "  Dependencies: Valid (pip check passed with 0 conflicts)" -ForegroundColor Green
    } else {
        Write-Host "  Dependencies: Conflicts detected: $PipCheck" -ForegroundColor Red
        $OverallStatus = "DEGRADED"
    }
}

# 3. Database Check
Write-Host "`n[3/7] Database & Schema Integrity" -ForegroundColor Yellow
$DbPath = "data/training.sqlite3"
if (Test-Path "$ProjectRoot\$DbPath") {
    $DbCheckJson = & $PythonExe -m certigrade --db $DbPath check 2>$null
    if ($LASTEXITCODE -eq 0 -and $DbCheckJson) {
        try {
            $CheckObj = $DbCheckJson | ConvertFrom-Json
            Write-Host "  Database File  : $DbPath (Found)" -ForegroundColor Green
            Write-Host "  Integrity      : $($CheckObj.integrity)" -ForegroundColor Green
            Write-Host "  Schema Version : $($CheckObj.schema_version)" -ForegroundColor Green
            Write-Host "  Foreign Keys   : $($CheckObj.foreign_key_errors.Count) errors" -ForegroundColor Green
            Write-Host "  Audit Validity : $($CheckObj.audit_valid)" -ForegroundColor Green
            Write-Host "  Audit Events   : $($CheckObj.audit_events) tamper-evident records" -ForegroundColor Green
        } catch {
            Write-Host "  Database Check output invalid JSON: $DbCheckJson" -ForegroundColor Red
            $OverallStatus = "UNHEALTHY"
        }
    } else {
        Write-Host "  Database Check command failed!" -ForegroundColor Red
        $OverallStatus = "UNHEALTHY"
    }
} else {
    Write-Host "  Database File: MISSING ($DbPath)" -ForegroundColor Red
    $OverallStatus = "UNHEALTHY"
}

# 4. Web Port Status
Write-Host "`n[4/7] Web Port & Listener" -ForegroundColor Yellow
$PortFile = "$ProjectRoot\.certigrade.port"
if (Test-Path $PortFile) {
    $SavedPort = Get-Content $PortFile -ErrorAction SilentlyContinue
    if ($SavedPort -match '^[0-9]+$') {
        $Port = [int]$SavedPort
    }
}

function Test-PortListening([string]$ip, [int]$p) {
    try {
        $client = New-Object System.Net.Sockets.TcpClient
        $iar = $client.BeginConnect($ip, $p, $null, $null)
        $wait = $iar.AsyncWaitHandle.WaitOne(1000, $false)
        if ($wait -and $client.Connected) {
            $client.EndConnect($iar)
            $client.Close()
            return $true
        }
        $client.Close()
        return $false
    } catch {
        return $false
    }
}

$IsListening = Test-PortListening $HostAddress $Port
if ($IsListening) {
    Write-Host "  Port $Port ($HostAddress): LISTENING (CertiGrade server is running)" -ForegroundColor Green
} else {
    Write-Host "  Port $Port ($HostAddress): NOT LISTENING (Run .\START_CERTIGRADE.ps1 to start)" -ForegroundColor DarkGray
}

# 5. GUI & API Endpoint Check
Write-Host "`n[5/7] GUI & Healthz Endpoint" -ForegroundColor Yellow
if ($IsListening) {
    try {
        $Healthz = Invoke-RestMethod -Uri "http://${HostAddress}:${Port}/healthz" -UseBasicParsing -TimeoutSec 2 -ErrorAction Stop
        Write-Host "  Endpoint /healthz : Status = $($Healthz.status), Mode = $($Healthz.mode)" -ForegroundColor Green
        
        $IndexResp = Invoke-WebRequest -Uri "http://${HostAddress}:${Port}/" -UseBasicParsing -TimeoutSec 2 -ErrorAction Stop
        if ($IndexResp.StatusCode -eq 200 -and $IndexResp.Content -like "*CertiGrade*") {
            Write-Host "  GUI Landing Page  : HTTP 200 OK (CertiGrade GUI HTML delivered)" -ForegroundColor Green
        } else {
            Write-Host "  GUI Landing Page  : Unexpected response code $($IndexResp.StatusCode)" -ForegroundColor Red
        }
    } catch {
        Write-Host "  Failed to query web server: $_" -ForegroundColor Red
        $OverallStatus = "DEGRADED"
    }
} else {
    Write-Host "  Server is offline. GUI check skipped." -ForegroundColor DarkGray
}

# 6. Evaluation Worker Status
Write-Host "`n[6/7] Evaluation Worker Status" -ForegroundColor Yellow
Write-Host "  Status: DEFERRED TO PHASE 2" -ForegroundColor Cyan
Write-Host "  Phase 1 Note: Background evaluation worker is not required for GUI/DB operations." -ForegroundColor DarkGray
if (Test-Path "$ProjectRoot\$DbPath") {
    $QueuedJobs = & $PythonExe -c "import sqlite3; db=sqlite3.connect('data/training.sqlite3'); print(db.execute('SELECT COUNT(*) FROM jobs WHERE status=\"queued\"').fetchone()[0])" 2>$null
    if ($QueuedJobs) {
        Write-Host "  Queued Assessment Jobs: $QueuedJobs" -ForegroundColor DarkGray
    } else {
        Write-Host "  Queued Assessment Jobs: 0" -ForegroundColor DarkGray
    }
}

# 7. Local LLM / Ollama Status
Write-Host "`n[7/7] Local LLM / Ollama Status" -ForegroundColor Yellow
Write-Host "  Status: DEFERRED TO PHASE 2" -ForegroundColor Cyan
try {
    $OllamaResp = Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/tags" -TimeoutSec 1 -ErrorAction SilentlyContinue
    if ($OllamaResp -and $OllamaResp.models) {
        Write-Host "  Local Ollama Service: ONLINE (Available for Phase 2 evaluation backend)" -ForegroundColor Green
    } else {
        Write-Host "  Local Ollama Service: OFFLINE (Not required for Phase 1)" -ForegroundColor DarkGray
    }
} catch {
    Write-Host "  Local Ollama Service: OFFLINE (Not required for Phase 1)" -ForegroundColor DarkGray
}

Write-Host "`n============================================================" -ForegroundColor Cyan
Write-Host "  Overall Phase 1 Health: $OverallStatus" -ForegroundColor $(if ($OverallStatus -eq "HEALTHY") { "Green" } else { "Yellow" })
Write-Host "============================================================" -ForegroundColor Cyan
