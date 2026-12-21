# Manual synthetic-only qualification; run in regular host PowerShell, no real data.
param([Parameter(Mandatory=$true)][string]$Evidence)
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
if (Test-Path -LiteralPath $Evidence) { throw 'Use a new evidence directory' }
New-Item -ItemType Directory -Path $Evidence | Out-Null
$env:PYTHONPATH=Join-Path $root 'src'
$launcher=Join-Path $env:SystemRoot 'System32\WindowsSandbox.exe'
if (!(Test-Path -LiteralPath $launcher -PathType Leaf)) { throw 'Sandbox launcher absent' }
Push-Location -LiteralPath $root
try {
    $prep=& py.exe -3.11 -c "import json,sys,tempfile; from xtrust.infrastructure.sandbox_v2 import prepare; print(json.dumps(prepare(tempfile.gettempdir(),sys.argv[1],sys.argv[2])))" $Evidence (Join-Path $PSScriptRoot 'observe_s002_guest_v2.ps1')
    if ($LASTEXITCODE -ne 0) { throw 'Synthetic staging failed' }
    $control=$prep | ConvertFrom-Json
    Start-Process -FilePath $launcher -ArgumentList ('"'+$control.config+'"') | Out-Null
    Write-Host 'Wait for the synthetic observation, close Sandbox manually, then press Enter.'
    Write-Host ('Expected receipt: '+(Join-Path $control.stage 'output\observation-v2.json'))
    Read-Host 'Press Enter only after closing Sandbox' | Out-Null
    $review=& py.exe -3.11 -c "import sys,json; from xtrust.infrastructure.sandbox_v2 import collect; print(json.dumps(collect(sys.argv[1])))" $Evidence
    if ($LASTEXITCODE -ne 0) { throw 'Observation collection failed; no qualification' }
    $review | Write-Host
} catch {
    $_.ToString() | Set-Content -LiteralPath (Join-Path $Evidence 'ERROR.txt') -Encoding UTF8
    throw
} finally {
    Pop-Location
}
