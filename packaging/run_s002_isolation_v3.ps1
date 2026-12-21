# Native frozen scientific worker, synthetic only. Never maps a project store.
param([Parameter(Mandatory=$true)][string]$Evidence,[Parameter(Mandatory=$true)][string]$ExpectedExe)
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
if (Test-Path -LiteralPath $Evidence) { throw 'Use new evidence directory' }
New-Item -ItemType Directory -Path $Evidence | Out-Null
$env:PYTHONPATH=Join-Path $root 'src'
$launcher=Join-Path $env:SystemRoot 'System32\WindowsSandbox.exe'
if (!(Test-Path -LiteralPath $launcher -PathType Leaf)) { throw 'Sandbox launcher absent' }
$runtime=Join-Path $root 'dist\X_TRUST_AURORA'
$python=Join-Path $root '.venv\Scripts\python.exe'
if (!(Test-Path -LiteralPath $python -PathType Leaf)) { throw 'Acceptance venv unavailable' }
Push-Location -LiteralPath $root
try {
    $prep=& $python -c "import json,sys,tempfile; from xtrust.infrastructure.sandbox_v3 import prepare; print(json.dumps(prepare(tempfile.gettempdir(),sys.argv[1],sys.argv[2],sys.argv[3])))" $Evidence $runtime ($ExpectedExe.ToLowerInvariant())
    if ($LASTEXITCODE -ne 0) { throw 'V3 staging failed' }
    $control=$prep | ConvertFrom-Json
    Start-Process -FilePath $launcher -ArgumentList ('"'+$control.config+'"') | Out-Null
    Write-Host 'Wait for worker-v3.json, close Sandbox manually, then press Enter. No real data.'
    Write-Host ('Expected receipt: '+(Join-Path $control.stage 'output\worker-v3.json'))
    Read-Host 'Press Enter only after closing Sandbox' | Out-Null
    $review=& $python -c "import sys,json; from xtrust.infrastructure.sandbox_v3 import collect; print(json.dumps(collect(sys.argv[1])))" $Evidence
    if ($LASTEXITCODE -ne 0) { throw 'Worker observation collection failed; no qualification' }
    $review | Write-Host
} catch {
    $_.ToString() | Set-Content -LiteralPath (Join-Path $Evidence 'ERROR.txt') -Encoding UTF8
    throw
} finally { Pop-Location }
