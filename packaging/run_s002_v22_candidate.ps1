# X-TRUST S002 v2.2 candidate: non-destructive, fail-closed Windows evaluation.
# This script NEVER unlocks production data, changes the accepted repository, or claims physical PASS.
param([switch]$FullWindowsQualification)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
$evidence = Join-Path $env:USERPROFILE "X_TRUST_S002_V22_EVIDENCE_$stamp"
New-Item -ItemType Directory -Force -Path $evidence | Out-Null
Push-Location $root
try {
    $python = (Get-Command py.exe -ErrorAction Stop).Source
    & $python -3.11 --version
    if ($LASTEXITCODE -ne 0) { throw 'Python 3.11 unavailable: BLOCKED' }
    $env:PYTHONPATH = Join-Path $root 'src'
    $env:PYTHONUTF8 = '1'
    $env:PYTHONIOENCODING = 'utf-8'
    $log = Join-Path $evidence 'S002_V22_TESTS.txt'
    $testOutput = & $python -3.11 -m unittest discover -s tests\unit -p 'test_s002_*.py' -v 2>&1
    $testExit = $LASTEXITCODE
    $testOutput | Out-File -FilePath $log -Encoding utf8
    if ($testExit -ne 0) { throw 'S002 focused regression failed' }
    $output = Get-Content -LiteralPath $log -Raw
    if ($output -notmatch 'Ran (\d+) tests') { throw 'Missing test total' }
    Write-Host "S002 focused test count: $($Matches[1]) (check SKIP in receipt)" -ForegroundColor Cyan
    if ($FullWindowsQualification) {
        & (Join-Path $PSScriptRoot 'qualify_s002_windows.ps1') -Evidence $evidence -SkipDependencies
        if ($LASTEXITCODE -ne 0) { throw 'Windows qualification failed' }
    }
    $status = [ordered]@{
        stage='S002 V2.2 PARTIAL CANDIDATE'
        scientific_access='BLOCKED'
        physical_acceptance='PENDING'
        isolation='NOT QUALIFIED'
        accepted='NO'
        source_commit=(& git rev-parse HEAD)
        source_tree=(& git rev-parse HEAD^{tree})
        generated_utc=[DateTime]::UtcNow.ToString('o')
    }
    $status | ConvertTo-Json -Depth 5 | Set-Content (Join-Path $evidence 'CANDIDATE_STATUS.json') -Encoding UTF8
    Write-Host "Evidence: $evidence" -ForegroundColor Cyan
} finally { Pop-Location }
