<#
  install-task.ps1 - register a nightly Windows Scheduled Task that reruns the
  gremlin so your wacky (or pinned drawing) numbers refresh each day.

  Usage (from the repo root):
      powershell -ExecutionPolicy Bypass -File scripts\install-task.ps1
      powershell -ExecutionPolicy Bypass -File scripts\install-task.ps1 -Config "$HOME\.stats-gremlin\config.json"
      powershell -ExecutionPolicy Bypass -File scripts\install-task.ps1 -At 1:00AM

  -Config pins a painted drawing (passed to regen.py --config). Omit for random.
#>
param(
  [string]$At = "1:00AM",
  [string]$Config = "",
  [string]$TaskName = "ClaudeStatsGremlin"
)

$ErrorActionPreference = "Stop"
$repo   = Split-Path -Parent $PSScriptRoot
$script = Join-Path $repo "gremlin\regen.py"

# Find pythonw.exe (no console window). Fall back to python.exe.
$py = (Get-Command pythonw.exe -ErrorAction SilentlyContinue).Source
if (-not $py) { $py = (Get-Command python.exe -ErrorAction SilentlyContinue).Source }
if (-not $py) { throw "Python not found on PATH. Install Python 3 and retry." }

$argline = "`"$script`""
if ($Config) { $argline += " --config `"$Config`"" }

$action   = New-ScheduledTaskAction -Execute $py -Argument $argline
$trigger  = New-ScheduledTaskTrigger -Daily -At $At
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Settings $settings `
  -Description "Nightly reroll of the Claude Code stats easter-egg (isolated sandbox folder only)." -Force | Out-Null

Write-Host "Installed task '$TaskName' (daily at $At)."
Write-Host "Interpreter: $py"
Write-Host "Runs: $script $(if($Config){"--config $Config"}else{"(random)"})"
Write-Host "Running once now..."
& $py $script $(if ($Config) { "--config"; $Config })
