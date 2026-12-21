param([Parameter(Mandatory=$true)][string]$Python,[Parameter(Mandatory=$true)][string]$Evidence,[int]$MinimumTests=215)
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $root
New-Item -ItemType Directory -Force -Path $Evidence | Out-Null
$env:PYTHONPATH=Join-Path $root 'src'
$env:PYTHONUTF8='1'
$env:PYTHONIOENCODING='utf-8'
$ErrorActionPreference='Continue'
$log=@(& $Python -m unittest discover -s tests -v 2>&1 | ForEach-Object { "$_" })
$code=$LASTEXITCODE
$ErrorActionPreference='Stop'
$log | Set-Content (Join-Path $Evidence 'REGRESSION.txt') -Encoding UTF8
$log | ForEach-Object { Write-Host $_ }
$joined = $log -join "`n"
if ($joined -notmatch '(?m)^Ran (\d+) tests?\b') { throw 'Regression count missing' }
$testCount = [int]$Matches[1]
if ($code -ne 0 -or $testCount -lt $MinimumTests -or $joined -notmatch '(?m)^OK\s*$') { throw "Regression failed (count=$testCount, exit=$code)" }

& (Join-Path $PSScriptRoot 'build_windows.ps1') -Python $Python
$exe=Join-Path $root 'dist\X_TRUST_AURORA\X_TRUST_AURORA.exe'
$receipt=Join-Path $Evidence 'SMOKE.json'
Remove-Item -LiteralPath $receipt -ErrorAction SilentlyContinue
$env:XTRUST_SMOKE_RECEIPT=$receipt
try {
    $proc=Start-Process -FilePath $exe -PassThru
    if (!$proc.WaitForExit(30000)) { $proc.Kill(); throw 'Smoke timeout' }
    if (($proc.ExitCode -ne 0) -or !(Test-Path $receipt)) { throw 'Smoke failed' }
} finally { Remove-Item Env:XTRUST_SMOKE_RECEIPT -ErrorAction SilentlyContinue }
$workbenchReceipt=Join-Path $Evidence 'WORKBENCH_SMOKE.json'
$env:XTRUST_WORKBENCH_RECEIPT=$workbenchReceipt
try {
    $proc=Start-Process -FilePath $exe -PassThru
    if (!$proc.WaitForExit(60000)) { $proc.Kill(); throw 'Workbench smoke timeout' }
    if (($proc.ExitCode -ne 0) -or !(Test-Path -LiteralPath $workbenchReceipt)) { throw 'Workbench smoke failed' }
    $ui=Get-Content -Raw -LiteralPath $workbenchReceipt | ConvertFrom-Json
    if ($ui.catalog_tabs -ne 72 -or $ui.routed_tabs -ne 72 -or $ui.qml_tabs_checked -ne 72 -or $ui.actual_qml_action_signal -ne 'BLOCKED' -or $ui.production_access -ne 'BLOCKED') { throw 'Workbench receipt mismatch' }
} finally { Remove-Item Env:XTRUST_WORKBENCH_RECEIPT -ErrorAction SilentlyContinue }
$workerReceipt=Join-Path $Evidence 'PROJECTED_WORKER_SMOKE.json'
$env:XTRUST_WORKER_SMOKE_RECEIPT=$workerReceipt
try {
    $proc=Start-Process -FilePath $exe -ArgumentList '--fixed-worker-smoke' -PassThru
    if (!$proc.WaitForExit(90000)) { $proc.Kill(); throw 'Frozen worker smoke timeout' }
    if (($proc.ExitCode -ne 0) -or !(Test-Path $workerReceipt)) { throw 'Frozen worker smoke failed' }
    $w=Get-Content -Raw -LiteralPath $workerReceipt | ConvertFrom-Json
    if ($w.purpose -ne 'SYNTHETIC_ONLY' -or $w.result.payload.train_rows -ne 60 -or $w.result.payload.result.median -ne 29.5 -or $w.profile.windows_job_assigned -ne $true -or $w.scientific_access -ne 'BLOCKED') { throw 'Frozen worker receipt mismatch' }
} finally { Remove-Item Env:XTRUST_WORKER_SMOKE_RECEIPT -ErrorAction SilentlyContinue }
Get-FileHash -LiteralPath $exe -Algorithm SHA256 | ConvertTo-Json | Set-Content (Join-Path $Evidence 'EXE_HASH.json') -Encoding UTF8
& $Python -m pip freeze | Set-Content (Join-Path $Evidence 'DEPENDENCIES.txt') -Encoding UTF8
git rev-parse HEAD | Set-Content (Join-Path $Evidence 'COMMIT.txt')
git bundle create (Join-Path $Evidence 'SOURCE.bundle') --all
if ($LASTEXITCODE -ne 0) { throw 'Bundle failed' }
$ErrorActionPreference='Continue'
git bundle verify (Join-Path $Evidence 'SOURCE.bundle') 2>&1 | Out-File (Join-Path $Evidence 'EVIDENCE_BUNDLE_VERIFY.txt') -Encoding UTF8
$verifyExit=$LASTEXITCODE
$ErrorActionPreference='Stop'
if ($verifyExit -ne 0) { throw 'Bundle verification failed' }
Write-Host 'Automated candidate checks complete; physical and security acceptance remain pending.'

$provenancePath=Join-Path $Evidence 'CODE_PROVENANCE.json'
if (Test-Path -LiteralPath $provenancePath) {
    $prov=Get-Content -Raw -LiteralPath $provenancePath | ConvertFrom-Json
    $prov | Add-Member -NotePropertyName input_bundle_sha256 -NotePropertyValue $prov.bundle_sha256 -Force
    $prov.bundle_sha256=(Get-FileHash -LiteralPath (Join-Path $Evidence 'SOURCE.bundle') -Algorithm SHA256).Hash.ToLowerInvariant()
    $prov | ConvertTo-Json | Set-Content -LiteralPath $provenancePath -Encoding UTF8
}
