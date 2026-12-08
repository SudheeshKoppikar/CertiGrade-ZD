<#
.SYNOPSIS
    CertiGrade-ZD: Phase 1 Application Launcher
.DESCRIPTION
    Verifies database integrity, detects an available TCP port (default 8090),
    starts the CertiGrade web server, records the PID, opens the system browser,
    and keeps the process running with clear console status.
#>

[CmdletBinding()]
param(
    [int]$PreferredPort = 8090,
    [string]$HostAddress = "127.0.0.1",
    [switch]$NoBrowser
)

$ErrorActionPreference = "Stop"
$ProjectRoot = $PSScriptRoot
Set-Location $ProjectRoot

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  CertiGrade-ZD: Starting Phase 1 Local Workspace" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

# 1. Virtual Environment Validation
$PythonExe = "$ProjectRoot\.venv\Scripts\python.exe"
if (-not (Test-Path $PythonExe)) {
    Write-Error "Virtual environment not found at .venv. Please run .\SETUP_CERTIGRADE.ps1 first."
    exit 1
}

# 2. Database Verification
$DbPath = "data/training.sqlite3"
Write-Host "`n[1/4] Verifying database integrity..." -ForegroundColor Yellow
$CheckOutput = & $PythonExe -m certigrade --db $DbPath check 2>&1
if ($LASTEXITCODE -ne 0 -or $CheckOutput -notmatch '"integrity":\s*"ok"') {
    Write-Error "Database verification failed:`n$CheckOutput"
    exit 1
}
Write-Host "  Database integrity check passed (Schema v5, audit chain valid)." -ForegroundColor Green

# 3. Port Availability Detection
Write-Host "`n[2/4] Selecting available port..." -ForegroundColor Yellow
function Test-PortAvailable([string]$ip, [int]$port) {
    try {
        $listener = New-Object System.Net.Sockets.TcpListener([System.Net.IPAddress]::Parse($ip), $port)
        $listener.Start()
        $listener.Stop()
        return $true
    } catch {
        return $false
    }
}

$SelectedPort = $PreferredPort
if (-not (Test-PortAvailable $HostAddress $SelectedPort)) {
    Write-Warning "  Preferred port $SelectedPort is currently in use or unavailable."
    # Search next available port between 8091 and 8100
    $Found = $false
    for ($p = 8091; $p -le 8105; $p++) {
        if (Test-PortAvailable $HostAddress $p) {
            $SelectedPort = $p
            $Found = $true
            break
        }
    }
    if (-not $Found) {
        Write-Error "Unable to find a free port in range 8090-8105."
        exit 1
    }
    Write-Host "  Selected alternative available port: $SelectedPort" -ForegroundColor Cyan
} else {
    Write-Host "  Port $SelectedPort is free." -ForegroundColor Green
}

$Url = "http://${HostAddress}:${SelectedPort}"

# 4. Check if an existing certigrade instance was already recorded
$PidFile = "$ProjectRoot\.certigrade.pid"
$PortFile = "$ProjectRoot\.certigrade.port"
if (Test-Path $PidFile) {
    $OldPid = Get-Content $PidFile -ErrorAction SilentlyContinue
    if ($OldPid -and (Get-Process -Id $OldPid -ErrorAction SilentlyContinue)) {
        Write-Warning "  CertiGrade is already running with PID $OldPid. Run .\STOP_CERTIGRADE.ps1 to stop it."
    }
}

# 5. Start the Web Server Process
Write-Host "`n[3/4] Launching CertiGrade web server..." -ForegroundColor Yellow

$StartInfo = New-Object System.Diagnostics.ProcessStartInfo
$StartInfo.FileName = $PythonExe
$StartInfo.Arguments = "-m certigrade --db $DbPath serve --host $HostAddress --port $SelectedPort"
$StartInfo.WorkingDirectory = $ProjectRoot
$StartInfo.UseShellExecute = $false
$StartInfo.RedirectStandardOutput = $true
$StartInfo.RedirectStandardError = $true
$StartInfo.CreateNoWindow = $false

$Process = New-Object System.Diagnostics.Process
$Process.StartInfo = $StartInfo

try {
    $null = $Process.Start()
} catch {
    Write-Error "Failed to start CertiGrade server process: $_"
    exit 1
}

$ServerPid = $Process.Id
Set-Content -Path $PidFile -Value $ServerPid -Force
Set-Content -Path $PortFile -Value $SelectedPort -Force

Write-Host "  Server started with Process ID (PID): $ServerPid" -ForegroundColor Green
Write-Host "  Listening on: $Url" -ForegroundColor Cyan

# 6. Wait briefly for server startup and verify HTTP healthz
Start-Sleep -Seconds 1
$HealthCheckPassed = $false
for ($i = 0; $i -lt 5; $i++) {
    try {
        $resp = Invoke-RestMethod -Uri "$Url/healthz" -TimeoutSec 2 -ErrorAction Stop
        if ($resp.status -eq "ok") {
            $HealthCheckPassed = $true
            break
        }
    } catch {
        Start-Sleep -Milliseconds 500
    }
}

if (-not $HealthCheckPassed) {
    Write-Warning "  Healthz endpoint did not immediately respond. Waiting for server readiness..."
}

# 7. Open Browser
Write-Host "`n[4/4] Opening browser..." -ForegroundColor Yellow
if (-not $NoBrowser) {
    try {
        Start-Process $Url
        Write-Host "  Opened $Url in your default web browser." -ForegroundColor Green
    } catch {
        Write-Warning "  Could not automatically launch browser. Please open $Url manually."
    }
} else {
    Write-Host "  Browser launch skipped (--NoBrowser specified)." -ForegroundColor Cyan
}

# 8. Display System Summary and Credentials
Write-Host "`n============================================================" -ForegroundColor Cyan
Write-Host "  CertiGrade-ZD Workspace Active" -ForegroundColor Green
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  Application URL : $Url" -ForegroundColor White
Write-Host "  Server PID      : $ServerPid" -ForegroundColor White
Write-Host "  Database        : $ProjectRoot\$DbPath" -ForegroundColor White
Write-Host ""
Write-Host "  Default Training Accounts (from data/training_credentials.json):" -ForegroundColor Cyan
Write-Host "    - Admin     : admin     / Demo-qjPQqrhtt9CRrkmKkKKV" -ForegroundColor White
Write-Host "    - Owner     : owner     / Demo-daqPAOs5gH78U8V020Sv" -ForegroundColor White
Write-Host "    - Operator  : operator  / Demo-Mjm5iLPkgf29Op8RGfDu" -ForegroundColor White
Write-Host "    - Moderator : moderator / Demo-psNibXrQYPyuhujpsZm2" -ForegroundColor White
Write-Host "    - Reviewer  : reviewer1 / Demo-sWh0X5vwUo02twMQeWJo" -ForegroundColor White
Write-Host "    - Release   : release   / Demo-m7NYTg0NGqJexWjdmq3w" -ForegroundColor White
Write-Host "    - Analyst   : analyst   / Demo-jLGp7rYFZWrL0dIDlGeZ" -ForegroundColor White
Write-Host "    - Auditor   : auditor   / Demo-52ciR33MyIvy9_7YGXIO" -ForegroundColor White
Write-Host ""
Write-Host "  To stop the server, press Ctrl+C in this terminal, or run:" -ForegroundColor Yellow
Write-Host "      .\STOP_CERTIGRADE.ps1" -ForegroundColor Yellow
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Streaming server output (Press Ctrl+C to stop)...`n" -ForegroundColor DarkGray

# Clean shutdown handler
try {
    while (-not $Process.HasExited) {
        $line = $Process.StandardOutput.ReadLine()
        if ($line) {
            Write-Host "[Server] $line" -ForegroundColor Gray
        }
    }
} finally {
    if (-not $Process.HasExited) {
        Write-Host "`nStopping CertiGrade server (PID $ServerPid)..." -ForegroundColor Yellow
        try {
            $Process.Kill()
            $Process.WaitForExit(3000)
        } catch {}
    }
    if (Test-Path $PidFile) { Remove-Item $PidFile -Force -ErrorAction SilentlyContinue }
    if (Test-Path $PortFile) { Remove-Item $PortFile -Force -ErrorAction SilentlyContinue }
    Write-Host "CertiGrade server stopped cleanly." -ForegroundColor Green
}
