# Run from a fresh checkout cloned from the verified candidate bundle. PS 5.1.
param([Parameter(Mandatory=$true)][string]$Evidence)
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
New-Item -ItemType Directory -Path $Evidence -Force | Out-Null
$venv=Join-Path $root '.venv'
$stage='preflight'
$rc=1
$commit=$null
$tree=$null
Push-Location -LiteralPath $root
try {
    $commit=(& git rev-parse HEAD).Trim()
    if ($LASTEXITCODE -ne 0) { throw 'Git unavailable' }
    $tree=(& git rev-parse 'HEAD^{tree}').Trim()
    if ($LASTEXITCODE -ne 0) { throw 'Tree unavailable' }
    if (& git status --porcelain) { throw 'Checkout is not clean' }
    $stage='host_acl_selftest'
    . (Join-Path $PSScriptRoot 's002_private_acl.ps1')
    Assert-XTrustPrivateEntry -Path (Split-Path -Parent $root) -ProtectedRoot
    Assert-XTrustPrivateEntry -Path $root
    $aclTest=@(& (Join-Path $PSScriptRoot 'test_s002_private_acl.ps1'))
    $aclTest | Set-Content -LiteralPath (Join-Path $Evidence 'HOST_ACL_SELFTEST.txt') -Encoding UTF8
    $aclTest | ForEach-Object { Write-Host $_ }
    $stage='dependencies'
    & py.exe -3.11 -m venv $venv
    if ($LASTEXITCODE -ne 0) { throw 'Python 3.11 unavailable' }
    $python=Join-Path $venv 'Scripts\python.exe'
    & $python -m pip install --disable-pip-version-check --no-input -r (Join-Path $PSScriptRoot 'requirements-s002-final.in')
    if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed' }
    & $python -m pip check
    if ($LASTEXITCODE -ne 0) { throw 'Dependency check failed' }
    & $python -m pip freeze | Set-Content -LiteralPath (Join-Path $Evidence 'DEPENDENCIES.txt') -Encoding UTF8
    $env:OPENBLAS_NUM_THREADS='1'
    $env:OMP_NUM_THREADS='1'
    $env:MKL_NUM_THREADS='1'
    $env:PYTHONPATH=Join-Path $root 'src'
    $stage='focused_regression'
    $old=$ErrorActionPreference
    $ErrorActionPreference='Continue'
    & $python -I (Join-Path $PSScriptRoot 's002_final_regression.py') (Join-Path $Evidence 'S002_COUNTS.json') 2>&1 | Tee-Object -FilePath (Join-Path $Evidence 'S002_REGRESSION.txt')
    $code=$LASTEXITCODE
    $ErrorActionPreference=$old
    $counts=Get-Content -Raw -LiteralPath (Join-Path $Evidence 'S002_COUNTS.json') | ConvertFrom-Json
    if ($code -ne 0 -or $counts.total -lt 418 -or $counts.skipped -ne 0 -or $counts.failures -ne 0 -or $counts.errors -ne 0) { throw 'Focused regression not clean; no qualification' }
    $stage='native_regression_build_smoke'
    & (Join-Path $PSScriptRoot 'qualify_windows.ps1') -Python $python -Evidence $Evidence -MinimumTests 685
    if ($LASTEXITCODE -ne 0) { throw 'Native qualification failed' }
    $stage='sandbox_preflight'
    & (Join-Path $PSScriptRoot 'probe_s002_sandbox.ps1') -Evidence (Join-Path $Evidence 'sandbox_preflight')
    $stage='automated_checks_finished'
    $rc=0
} catch {
    $_.ToString() | Set-Content -LiteralPath (Join-Path $Evidence 'ERROR.txt') -Encoding UTF8
    Write-Host $_ -ForegroundColor Red
} finally {
    [ordered]@{stage=$stage; exit_code=$rc; commit=$commit; tree=$tree; os=[Environment]::OSVersion.VersionString;
        automated_checks=($rc -eq 0); physical_acceptance='PENDING'; isolation='NOT QUALIFIED'; final_acceptance=$false;
        production_access='DEFAULT_BLOCKED_TRUSTED_LOCAL_OPT_IN'; g03_g07='PROJECT_EVIDENCE_REQUIRED'} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $Evidence 'RESULT.json') -Encoding UTF8
    Pop-Location
}
exit $rc
