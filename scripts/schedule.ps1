# Install, check, run or remove the Windows scheduled task for `conciertos scheduled`.
# Usage (Windows PowerShell 5.1):
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts/schedule.ps1 install [-Name X] [-Times 08:00,12:00,20:00] [-NoTelegram] [-NoPublish]
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts/schedule.ps1 status|run|remove [-Name X]
param(
    [Parameter(Mandatory = $true, Position = 0)]
    [ValidateSet('install', 'status', 'remove', 'run')]
    [string]$Command,
    [string]$Name = 'ConciertosTracker',
    [string[]]$Times = @('08:00', '12:00', '20:00'),
    [switch]$NoTelegram,
    [switch]$NoPublish
)
$ErrorActionPreference = 'Stop'
$Repo = Split-Path -Parent $PSScriptRoot
$Pythonw = Join-Path $Repo '.venv\Scripts\pythonw.exe'

function Get-Task { Get-ScheduledTask -TaskName $Name -ErrorAction SilentlyContinue }

switch ($Command) {
    'install' {
        if (-not (Test-Path $Pythonw)) {
            Write-Host "No .venv found at $Repo\.venv. Build it first:"
            Write-Host "  python -m venv .venv"
            Write-Host "  .venv\Scripts\python.exe -m pip install -r requirements.txt -e ."
            exit 1
        }
        $arg = '-m conciertos scheduled'
        if ($NoTelegram) { $arg += ' --no-telegram' }
        if ($NoPublish) { $arg += ' --no-publish' }
        $action = New-ScheduledTaskAction -Execute $Pythonw -Argument $arg -WorkingDirectory $Repo
        $triggers = @()
        foreach ($t in $Times) { $triggers += New-ScheduledTaskTrigger -Daily -At $t }
        $logon = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
        $logon.Delay = 'PT2M'
        $triggers += $logon
        $settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries `
            -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 30) -MultipleInstances IgnoreNew
        $principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Limited
        Register-ScheduledTask -TaskName $Name -Action $action -Trigger $triggers -Settings $settings `
            -Principal $principal -Force | Out-Null
        Write-Host "Installed task '$Name': daily at $($Times -join ', ') and 2 min after logon."
        Write-Host "Runs: $Pythonw $arg (in $Repo)"
    }
    'status' {
        $task = Get-Task
        if (-not $task) { Write-Host "Task '$Name' does not exist."; exit 1 }
        $info = Get-ScheduledTaskInfo -TaskName $Name
        Write-Host "Task:        $Name"
        Write-Host "State:       $($task.State)"
        Write-Host "Last run:    $($info.LastRunTime)"
        Write-Host "Last result: $($info.LastTaskResult)"
        Write-Host "Next run:    $($info.NextRunTime)"
        $log = Get-ChildItem (Join-Path $Repo 'var\logs') -Filter 'run-*.log' -ErrorAction SilentlyContinue |
            Sort-Object LastWriteTime -Descending | Select-Object -First 1
        if (-not $log) { Write-Host "No log yet in var\logs."; break }
        Write-Host "Newest log:  $($log.FullName) (written $($log.LastWriteTime))"
        $lines = Get-Content $log.FullName -Encoding UTF8 | Where-Object { $_ -match '^(HEALTH|COUNTS) ' }
        $lines | Select-Object -Last 12 | ForEach-Object { Write-Host "  $_" }
    }
    'run' {
        if (-not (Get-Task)) { Write-Host "Task '$Name' does not exist."; exit 1 }
        Start-ScheduledTask -TaskName $Name
        Write-Host "Started '$Name'. Check it in a minute with: status -Name $Name"
    }
    'remove' {
        if (-not (Get-Task)) { Write-Host "Task '$Name' does not exist."; exit 0 }
        Unregister-ScheduledTask -TaskName $Name -Confirm:$false
        Write-Host "Removed task '$Name'."
    }
}
