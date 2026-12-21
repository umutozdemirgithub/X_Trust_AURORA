# Manual synthetic-only Sandbox smoke. Does not qualify ISO-01..08.
param([Parameter(Mandatory=$true)][string]$Evidence)
$ErrorActionPreference='Stop'
if (Test-Path -LiteralPath $Evidence) { throw 'Use a new evidence directory' }
New-Item -ItemType Directory -Path $Evidence | Out-Null
$result=[ordered]@{status='BLOCKED';scientific_access='BLOCKED';native_launch=$false;guest_read='NOT RUN';guest_write='NOT RUN';isolation='NOT RUN';reason='Manual smoke only'}
try {
    $launcher=Join-Path $env:SystemRoot 'System32\WindowsSandbox.exe'
    if (!(Test-Path -LiteralPath $launcher -PathType Leaf)) { throw 'Windows Sandbox unavailable' }
    $root=Split-Path -Parent $PSScriptRoot
    $env:PYTHONPATH=Join-Path $root 'src'
    Push-Location -LiteralPath $root
    try {
    $stage=& py.exe -3.11 -c "from pathlib import Path; import tempfile; from xtrust.infrastructure.sandbox_staging import stage_probe; from xtrust.infrastructure.sandbox_launcher import prepare_observation_config; p=stage_probe(Path(tempfile.gettempdir()),b'XTRUST SYNTHETIC ONLY'); p.with_suffix('.wsb').write_bytes(prepare_observation_config(p,Path(r'packaging/observe_s002_guest.ps1').read_text(encoding='utf-8-sig'))); print(p)"
    if ($LASTEXITCODE -ne 0 -or !$stage) { throw 'Synthetic staging failed' }
    } finally { Pop-Location }
    $config="$stage.wsb"
    $result.stage=$stage
    $result.config_sha256=(Get-FileHash -LiteralPath $config -Algorithm SHA256).Hash
    Write-Host 'Wait for the automatic synthetic guest observation, then close Sandbox manually. Do not use real data.'
    $p=Start-Process -FilePath $launcher -ArgumentList ('"'+$config+'"') -PassThru
    $result.native_launch=$true
    $result.status='REVIEW_REQUIRED'
    $result.reason='Launcher invoked only; guest observations and termination require independent review'
} catch { $result.reason=$_.Exception.Message }
finally { $result | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $Evidence 'SANDBOX_LAUNCH.json') -Encoding UTF8 }
