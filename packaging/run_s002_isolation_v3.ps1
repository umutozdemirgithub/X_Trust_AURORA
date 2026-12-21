# Native frozen scientific worker, synthetic only. Never maps a project store.
param([Parameter(Mandatory=$true)][string]$Evidence,[Parameter(Mandatory=$true)][string]$ExpectedExe)
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
. (Join-Path $PSScriptRoot 's002_private_acl.ps1')
$base=Split-Path -Parent $root
Assert-XTrustPrivateEntry -Path $base -ProtectedRoot
Assert-XTrustPrivateEntry -Path $root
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
    Assert-XTrustPrivateEntry -Path (Split-Path -Parent $runtime)
    Assert-XTrustPrivateEntry -Path (Split-Path -Parent $Evidence)
    Assert-XTrustPrivateEntry -Path $Evidence
    $runtimeAclCount=Assert-XTrustPrivateTree -Path $runtime
    $prep=& $python -c "import json,sys; from xtrust.infrastructure.sandbox_v3 import prepare; print(json.dumps(prepare(sys.argv[4],sys.argv[1],sys.argv[2],sys.argv[3])))" $Evidence $runtime ($ExpectedExe.ToLowerInvariant()) $base
    if ($LASTEXITCODE -ne 0) { throw 'V3 staging failed' }
    $control=$prep | ConvertFrom-Json
    $stageAclCount=Assert-XTrustPrivateTree -Path $control.stage
    Assert-XTrustPrivateEntry -Path $control.config
    Start-Process -FilePath $launcher -ArgumentList ('"'+$control.config+'"') | Out-Null
    Write-Host 'Wait for worker-v3.json, close Sandbox manually, then press Enter. No real data.'
    Write-Host ('Expected receipt: '+(Join-Path $control.stage 'output\worker-v3.json'))
    $receipt=Join-Path $control.stage 'output\worker-v3.json'
    $deadline=[DateTime]::UtcNow.AddMinutes(3)
    while (!(Test-Path -LiteralPath $receipt -PathType Leaf)) {
        if ([DateTime]::UtcNow -ge $deadline) {
            throw 'Guest observation deadline exceeded; close Sandbox manually; no qualification'
        }
        Start-Sleep -Seconds 2
    }
    Write-Host 'Guest receipt detected. Close Sandbox manually now.'
    Read-Host 'Press Enter only after closing Sandbox' | Out-Null
    Assert-XTrustPrivateEntry -Path $base -ProtectedRoot
    Assert-XTrustPrivateEntry -Path $root
    Assert-XTrustPrivateEntry -Path (Split-Path -Parent $runtime)
    Assert-XTrustPrivateEntry -Path $Evidence
    if (!(Test-Path -LiteralPath (Join-Path $control.stage 'output\worker-v3.json') -PathType Leaf)) {
        throw 'Guest receipt absent; no qualification'
    }
    $runtimeAfter=Assert-XTrustPrivateTree -Path $runtime
    $stageAfter=Assert-XTrustPrivateTree -Path $control.stage
    Assert-XTrustPrivateEntry -Path $control.config
    if ($runtimeAfter -ne $runtimeAclCount -or $stageAfter -ne ($stageAclCount + 1)) {
        throw 'Workspace ACL entry count changed unexpectedly'
    }
    [ordered]@{status='REVIEW_REQUIRED';runtime_entries_before=$runtimeAclCount;runtime_entries_after=$runtimeAfter;
        stage_entries_before=$stageAclCount;stage_entries_after=$stageAfter;native_isolation_verified=$false;
        scientific_access='BLOCKED'} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $Evidence 'HOST_ACL_REVIEW.json') -Encoding UTF8
    $review=& $python -c "import sys,json; from xtrust.infrastructure.sandbox_v3 import collect; print(json.dumps(collect(sys.argv[1])))" $Evidence
    if ($LASTEXITCODE -ne 0) { throw 'Worker observation collection failed; no qualification' }
    $review | Write-Host
} catch {
    $_.ToString() | Set-Content -LiteralPath (Join-Path $Evidence 'ERROR.txt') -Encoding UTF8
    throw
} finally { Pop-Location }
