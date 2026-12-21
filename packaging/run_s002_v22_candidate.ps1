# Focused qualification only. Never authorizes production access.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$stamp = Get-Date -Format 'yyyyMMdd_HHmmss_fff'
$evidence = Join-Path $env:TEMP "X_TRUST_S002_CONSOLIDATED_$stamp"
New-Item -ItemType Directory -Path $evidence | Out-Null
$venv = Join-Path $evidence 'venv'
$logs = Join-Path $evidence 'logs'
New-Item -ItemType Directory -Path $logs | Out-Null
$zip = Join-Path $env:USERPROFILE "Downloads\X_TRUST_S002_V22_CONSOLIDATED_EVIDENCE_$stamp.zip"
$rc = 1
$stage = 'preflight'
Push-Location $root
try {
    $commit = & git rev-parse HEAD
    if ($LASTEXITCODE -ne 0) { throw 'Git HEAD unavailable' }
    $tree = & git rev-parse 'HEAD^{tree}'
    if ($LASTEXITCODE -ne 0) { throw 'Git tree unavailable' }
    if (& git status --porcelain --untracked-files=no) { throw 'Tracked source modified' }
    $stage = 'venv'
    & py.exe -3.11 -m venv $venv
    if ($LASTEXITCODE -ne 0) { throw 'venv failed' }
    $python = Join-Path $venv 'Scripts\python.exe'
    function Run-Logged([string]$arguments,[string]$name) {
        $p = Start-Process -FilePath $python -ArgumentList $arguments -WorkingDirectory $root -RedirectStandardOutput (Join-Path $logs "$name.stdout.log") -RedirectStandardError (Join-Path $logs "$name.stderr.log") -Wait -PassThru -NoNewWindow
        Get-Content (Join-Path $logs "$name.stdout.log") | ForEach-Object { Write-Host $_ }
        Get-Content (Join-Path $logs "$name.stderr.log") | ForEach-Object { Write-Host $_ }
        if ($p.ExitCode -ne 0) { throw "$name failed: $($p.ExitCode)" }
    }
    $stage = 'dependencies'
    Run-Logged ('-I -m pip install --disable-pip-version-check -r "' + (Join-Path $PSScriptRoot 'requirements-s002-hf03.lock') + '"') 'install'
    Run-Logged '-I -m pip check' 'pip_check'
    Run-Logged '-I -m pip freeze' 'freeze'
    $stage = 'regression'
    Run-Logged ('-I "' + (Join-Path $PSScriptRoot 's002_regression.py') + '" "' + (Join-Path $logs 'TEST_COUNTS.json') + '"') 'regression'
    $rc = 0
    $stage = 'finished'
} catch {
    $_.ToString() | Set-Content (Join-Path $logs 'ERROR.log')
    Write-Host $_ -ForegroundColor Red
} finally {
    [ordered]@{stage=$stage; exit_code=$rc; source_commit=$commit; source_tree=$tree; production_access='BLOCKED'; physical_acceptance='PENDING'; final_acceptance=$false} | ConvertTo-Json | Set-Content (Join-Path $logs 'RESULT.json') -Encoding UTF8
    Compress-Archive -Path "$logs\*" -DestinationPath $zip
    Get-FileHash -LiteralPath $zip -Algorithm SHA256
    Pop-Location
}
exit $rc
