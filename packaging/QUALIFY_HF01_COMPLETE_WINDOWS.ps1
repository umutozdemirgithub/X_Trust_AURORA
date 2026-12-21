param(
    [switch]$SkipInstall,
    [string]$CustodianDirectory = ''
)
$ErrorActionPreference = 'Stop'
if (-not $IsWindows -and $PSVersionTable.PSEdition -eq 'Core') {
    if (-not [Runtime.InteropServices.RuntimeInformation]::IsOSPlatform([Runtime.InteropServices.OSPlatform]::Windows)) { throw 'Windows only' }
}
$root = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $root
$stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
$evidence = Join-Path $root "HF01_WINDOWS_EVIDENCE_$stamp"
New-Item -Path $evidence -ItemType Directory -Force | Out-Null
$py = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $py)) {
    & py.exe -3.11 -m venv (Join-Path $root '.venv')
    if ($LASTEXITCODE -ne 0) { throw 'Python 3.11 venv creation failed' }
}
if (-not $SkipInstall) {
    & $py -m pip install --disable-pip-version-check --no-input -r (Join-Path $root 'requirements-native.lock')
    if ($LASTEXITCODE -ne 0) { throw 'Pinned dependency installation failed' }
    & $py -m pip install --disable-pip-version-check --no-input 'pytest>=8,<10' 'cryptography==45.0.7' 'scipy==1.16.3' 'scikit-learn==1.7.2' 'PyInstaller==6.16.0'
    if ($LASTEXITCODE -ne 0) { throw 'Scientific and build dependencies failed' }
}
& $py -m pip check
if ($LASTEXITCODE -ne 0) { throw 'pip check failed' }
$env:PYTHONPATH = Join-Path $root 'src'
$env:PYTHONUTF8 = '1'
$env:PYTHONIOENCODING = 'utf-8'
$env:QT_QPA_PLATFORM = 'offscreen'
& $py --version 2>&1 | Out-File (Join-Path $evidence 'PYTHON_VERSION.txt') -Encoding UTF8
& $py -m pip freeze | Out-File (Join-Path $evidence 'DEPENDENCIES.txt') -Encoding UTF8

function Run-TestSuite([string]$label,[string[]]$arguments) {
    $log = Join-Path $evidence "$label.log"
    $priorErrorAction = $ErrorActionPreference
    try {
        # PowerShell 5.1 may surface benign native stderr as NativeCommandError.
        $ErrorActionPreference = 'Continue'
        & $py @arguments 2>&1 | Tee-Object -FilePath $log
        $exit = $LASTEXITCODE
    } finally { $ErrorActionPreference = $priorErrorAction }
    if ($exit -ne 0) { throw "$label FAILED (exit $exit); inspect $log" }
}
Run-TestSuite 'HF01_EXPORTS' @('-m','pytest','-q','tests/unit/test_s002_hf01_verified_exports.py',
                  'tests/unit/test_s002_hf01_ui_route_inventory.py','tests/unit/test_s002_analysis_presentation.py')
Run-TestSuite 'PARQUET' @('-m','pytest','-q','tests/unit/test_s002_parquet.py')
Run-TestSuite 'FULL_REGRESSION' @('-m','pytest','-q','tests/unit','--disable-warnings')

# Separate actual QML load smoke, beyond structural source checks.
Run-TestSuite 'QML_OFFSCREEN' @('-m','pytest','-q','tests/unit/test_qml_smoke_hf01.py')
& (Join-Path $root 'packaging\build_windows.ps1') -Python $py 2>&1 | Tee-Object -FilePath (Join-Path $evidence 'BUILD_WINDOWS.log')
if ($LASTEXITCODE -ne 0) { throw 'Native Windows EXE build failed' }
$exe = Join-Path $root 'dist\X_TRUST_AURORA\X_TRUST_AURORA.exe'
if (-not (Test-Path -LiteralPath $exe)) { throw 'Native EXE missing' }
$env:XTRUST_SMOKE_RECEIPT = Join-Path $evidence 'SMOKE.json'
try {
    $proc = Start-Process -FilePath $exe -PassThru
    if (-not $proc.WaitForExit(35000)) { $proc.Kill(); throw 'Native smoke timeout' }
    if ($proc.ExitCode -ne 0 -or -not (Test-Path -LiteralPath $env:XTRUST_SMOKE_RECEIPT)) { throw 'Native smoke receipt failed' }
} finally { Remove-Item Env:XTRUST_SMOKE_RECEIPT -ErrorAction SilentlyContinue }
$env:XTRUST_WORKBENCH_RECEIPT = Join-Path $evidence 'WORKBENCH_SMOKE.json'
try {
    $proc = Start-Process -FilePath $exe -PassThru
    if (-not $proc.WaitForExit(65000)) { $proc.Kill(); throw 'Native workbench smoke timeout' }
    if ($proc.ExitCode -ne 0 -or -not (Test-Path -LiteralPath $env:XTRUST_WORKBENCH_RECEIPT)) { throw 'Workbench smoke receipt failed' }
    $r = Get-Content -Raw -LiteralPath $env:XTRUST_WORKBENCH_RECEIPT | ConvertFrom-Json
    if ($r.catalog_tabs -ne 72 -or $r.routed_tabs -ne 72 -or $r.qml_tabs_checked -ne 72) { throw '72-tab navigation inventory mismatch' }
} finally { Remove-Item Env:XTRUST_WORKBENCH_RECEIPT -ErrorAction SilentlyContinue }

# Optional ACL audit: never silently PASS uninspected private-key locations.
$aclStatus = 'PENDING_CUSTODIAN_DIRECTORY'
if ($CustodianDirectory) {
    $keys = @(Get-ChildItem -LiteralPath $CustodianDirectory -Recurse -Filter '*_private.pem' -File)
    if ($keys.Count -eq 0) { $aclStatus = 'PENDING_PRIVATE_KEYS_NOT_FOUND' }
    else {
        $risk = @()
        foreach ($key in $keys) {
            $acl = Get-Acl -LiteralPath $key.FullName
            if (-not $acl.AreAccessRulesProtected) { $risk += "$($key.FullName): inherited ACL" }
            foreach ($entry in $acl.Access) {
                if ($entry.AccessControlType -eq 'Allow' -and $entry.IdentityReference.Value -match '(Everyone|BUILTIN\\Users|Authenticated Users|Guests)') {
                    $risk += "$($key.FullName): broad group $($entry.IdentityReference.Value)"
                }
            }
        }
        $risk | Set-Content (Join-Path $evidence 'CUSTODIAN_ACL_FINDINGS.txt') -Encoding UTF8
        $aclStatus = if ($risk.Count) { 'FAIL_REVIEW_REQUIRED' } else { 'NO_BROAD_ACL_FOUND_MANUAL_REVIEW_REQUIRED' }
    }
}
# The ZIP contains plain source and a separate complete Git bundle. A plain extracted
# source directory does not have .git; report its provenance honestly.
$sourceCommit = ''
$sourceProvenance = ''
if (Test-Path -LiteralPath (Join-Path $root '.git')) {
    $sourceCommit = ((& git rev-parse HEAD) | Out-String).Trim()
    if ($LASTEXITCODE -ne 0) { throw 'Git source identity unavailable' }
    $sourceProvenance = 'GIT_WORKTREE'
} else {
    $manifestFile = Join-Path (Split-Path -Parent $root) 'HF01_STATUS.json'
    if (-not (Test-Path -LiteralPath $manifestFile)) { throw 'No Git history or archive manifest: cannot identify source' }
    $manifest = Get-Content -Raw -LiteralPath $manifestFile | ConvertFrom-Json
    $sourceCommit = $manifest.local_candidate_commit
    $sourceProvenance = 'ARCHIVE_MANIFEST_ONLY_REQUIRES_SHA256_VERIFICATION'
}
[ordered]@{
    base_commit = 'cca54755c33f0d510b147aa603ab93d085f34915'
    current_local_commit = $sourceCommit
    source_identity_type = $sourceProvenance
    exe_sha256 = (Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash.ToLowerInvariant()
    automated_stage = 'COMPLETED_IF_ALL_LOGS_HAVE_PASSED'
    native_smoke = 'COMPLETED'
    scientific_47_gui_end_to_end = 'PENDING_PHYSICAL'
    functional_72_subtabs = 'PENDING_PHYSICAL'
    dark_light_dpi_hover_pan_fullscreen = 'PENDING_PHYSICAL'
    custody_acl = $aclStatus
    production_os_isolation = 'NOT_QUALIFIED_EXCLUDED_FROM_S002_CLOSE'
    physical_acceptance = 'PENDING_USER_SIGNOFF'
    github_sync = 'PENDING_AFTER_PHYSICAL_ACCEPTANCE'
    google_drive_sync = 'PENDING_AFTER_PHYSICAL_ACCEPTANCE'
} | ConvertTo-Json -Depth 4 | Set-Content (Join-Path $evidence 'HF01_WINDOWS_ACCEPTANCE.json') -Encoding UTF8
Write-Host "AUTOMATED QUALIFICATION FINISHED. Physical acceptance is NOT automatic." -ForegroundColor Yellow
Write-Host "EVIDENCE: $evidence"
