<#
  uninstall.ps1 - full teardown. Removes the scheduled task and deletes ALL fake
  data the gremlin created. Leaves this repo and your real Claude data untouched.

  Usage:
      powershell -ExecutionPolicy Bypass -File scripts\uninstall.ps1
#>
param(
  [string]$TaskName = "ClaudeStatsGremlin",
  [string]$Folder   = "stats-gremlin-sandbox"
)

$repo   = Split-Path -Parent $PSScriptRoot
$script = Join-Path $repo "gremlin\regen.py"
$py = (Get-Command python.exe -ErrorAction SilentlyContinue).Source

Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction SilentlyContinue
Write-Host "Removed scheduled task '$TaskName' (if it existed)."

if ($py) {
  & $py $script --folder $Folder --clear
} else {
  $claude = if ($env:CLAUDE_CONFIG_DIR) { $env:CLAUDE_CONFIG_DIR } else { Join-Path $HOME ".claude" }
  Remove-Item -Recurse -Force (Join-Path $claude "projects\$Folder") -ErrorAction SilentlyContinue
  Write-Host "Removed sandbox folder '$Folder'."
}
Remove-Item -Recurse -Force (Join-Path $HOME ".stats-gremlin") -ErrorAction SilentlyContinue
Write-Host "Done. Refresh the stats view; your numbers are back to real."
