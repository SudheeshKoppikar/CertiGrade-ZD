<#
.SYNOPSIS
    CertiGrade-ZD: Safe Process Stopper
.DESCRIPTION
    Safely terminates the CertiGrade web server process using the PID recorded
    by START_CERTIGRADE.ps1. Does NOT kill unrelated Python processes.
#>

[CmdletBinding()]
param()

$ProjectRoot = $PSScriptRoot
Set-Location $ProjectRoot

$PidFile = "$ProjectRoot\.certigrade.pid"
$PortFile = "$ProjectRoot\.certigrade.port"

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  CertiGrade-ZD: Stopping Server Process" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

$Stopped = $false

# 1. Try recorded PID file
if (Test-Path $PidFile) {
    $SavedPid = Get-Content $PidFile -ErrorAction SilentlyContinue
    if ($SavedPid) {
        Write-Host "Found recorded PID: $SavedPid" -ForegroundColor Cyan
        try {
            $Proc = Get-Process -Id $SavedPid -ErrorAction Stop
            # Verify process name is Python
            if ($Proc.ProcessName -like "*python*") {
                Write-Host "Terminating CertiGrade process (PID: $SavedPid, Name: $($Proc.ProcessName))..." -ForegroundColor Yellow
                Stop-Process -Id $SavedPid -Force
                $Stopped = $true
                Write-Host "Process $SavedPid terminated successfully." -ForegroundColor Green
            } else {
                Write-Warning "PID $SavedPid belongs to '$($Proc.ProcessName)', not a Python process. Skipping."
            }
        } catch {
            Write-Host "Process $SavedPid is no longer running." -ForegroundColor DarkGray
        }
    }
    Remove-Item $PidFile -Force -ErrorAction SilentlyContinue
}

# 2. Check if a process is still holding the recorded port or 8090
$TargetPort = 8090
if (Test-Path $PortFile) {
    $RecordedPort = Get-Content $PortFile -ErrorAction SilentlyContinue
    if ($RecordedPort -match '^[0-9]+$') {
        $TargetPort = [int]$RecordedPort
    }
    Remove-Item $PortFile -Force -ErrorAction SilentlyContinue
}

# Find TCP listener on target port using Get-NetTCPConnection
try {
    $Connections = Get-NetTCPConnection -LocalPort $TargetPort -State Listen -ErrorAction SilentlyContinue
    if ($Connections) {
        foreach ($conn in $Connections) {
            $OwningPid = $conn.OwningProcess
            if ($OwningPid -and $OwningPid -ne 0) {
                try {
                    $Proc = Get-Process -Id $OwningPid -ErrorAction Stop
                    # Verify command line via WMI/CimInstance to ensure it's certigrade
                    $CimProc = Get-CimInstance Win32_Process -Filter "ProcessId = $OwningPid" -ErrorAction SilentlyContinue
                    if ($CimProc -and $CimProc.CommandLine -like "*certigrade*") {
                        Write-Host "Found CertiGrade process on port $TargetPort (PID: $OwningPid). Stopping..." -ForegroundColor Yellow
                        Stop-Process -Id $OwningPid -Force
                        $Stopped = $true
                        Write-Host "CertiGrade process on port $TargetPort terminated." -ForegroundColor Green
                    }
                } catch {}
            }
        }
    }
} catch {}

if ($Stopped) {
    Write-Host "`nCertiGrade-ZD web server has been stopped." -ForegroundColor Green
} else {
    Write-Host "`nNo running CertiGrade-ZD server was found on port $TargetPort." -ForegroundColor DarkGray
}
Write-Host "============================================================" -ForegroundColor Cyan
