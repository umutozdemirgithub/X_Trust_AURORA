[CmdletBinding()]
param([string]$Python = '', [switch]$SkipInstall)
$ErrorActionPreference = 'Stop'
if ($env:OS -ne 'Windows_NT') { throw 'Windows only' }
$root = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $root
$stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
$evidence = Join-Path (Split-Path -Parent $root) "HF02_INTEGRATED_WINDOWS_EVIDENCE_$stamp"
New-Item -ItemType Directory -Path $evidence -ErrorAction Stop | Out-Null
if (!$Python) {
    $Python = Join-Path $root '.venv\Scripts\python.exe'
    if (!(Test-Path -LiteralPath $Python)) {
        & py.exe -3.11 -m venv (Join-Path $root '.venv')
        if ($LASTEXITCODE -ne 0) { throw 'Python 3.11 venv creation failed' }
    }
}
$Python = (Resolve-Path -LiteralPath $Python).Path
$env:PYTHONPATH = Join-Path $root 'src'
$env:PYTHONUTF8 = '1'
$env:PYTHONIOENCODING = 'utf-8'
$env:QT_QPA_PLATFORM = 'offscreen'
# Do not inherit a research-access override from the parent terminal.
Remove-Item Env:XTRUST_TRUSTED_LOCAL_RESEARCH -ErrorAction SilentlyContinue
# Verify complete extracted source before installing/building. Source manifest is adjacent to X_TRUST.
$sourceManifest = Join-Path (Split-Path -Parent $root) 'SOURCE_SHA256.json'
if (!(Test-Path -LiteralPath $sourceManifest)) { throw 'Source manifest missing; extract the full ZIP' }
$manifest = Get-Content -Raw -LiteralPath $sourceManifest | ConvertFrom-Json
foreach ($item in $manifest.files) {
    $path = Join-Path $root $item.path
    if (!(Test-Path -LiteralPath $path -PathType Leaf)) { throw "Missing source: $($item.path)" }
    $hash = (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($hash -ne $item.sha256) { throw "Source mismatch: $($item.path)" }
}
"Authenticated against supplied archive manifest (not independent signature): $($manifest.commit)" |
    Set-Content -LiteralPath (Join-Path $evidence 'SOURCE_VERIFICATION.txt') -Encoding UTF8
function Invoke-Logged([string]$Label,[string[]]$ArgsList) {
    $old = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        & $Python @ArgsList 2>&1 | Tee-Object -FilePath (Join-Path $evidence "$Label.log")
        $code = $LASTEXITCODE
    } finally { $ErrorActionPreference = $old }
    if ($code -ne 0) { throw "$Label failed ($code); see evidence in $evidence" }
}
if (!$SkipInstall) {
    Invoke-Logged 'INSTALL_NATIVE' @('-m','pip','install','--disable-pip-version-check','-r',(Join-Path $root 'requirements-native.lock'))
    Invoke-Logged 'INSTALL_SCIENCE' @('-m','pip','install','--disable-pip-version-check','pytest>=8,<10','cryptography==45.0.7','scipy==1.16.3','scikit-learn==1.7.2','PyInstaller==6.16.0')
}
Invoke-Logged 'PIP_CHECK' @('-m','pip','check')
Invoke-Logged 'PYTHON_VERSION' @('--version')
Invoke-Logged 'DEPENDENCIES' @('-m','pip','freeze')
Invoke-Logged 'FULL_REGRESSION' @('-m','pytest','-q','tests/unit','--disable-warnings')
Invoke-Logged '47_QML_SCIENCE_ROUTES' @('tests/unit/test_hf02_integrated_workflow.py','--routes-probe')
$old = $ErrorActionPreference
try {
    $ErrorActionPreference = 'Continue'
    & (Join-Path $root 'packaging\build_windows.ps1') -Python $Python 2>&1 |
        Tee-Object -FilePath (Join-Path $evidence 'BUILD.log')
    $buildExit = $LASTEXITCODE
} finally { $ErrorActionPreference = $old }
if ($buildExit -ne 0) { throw 'Native build failed' }
$exe = Join-Path $root 'dist\X_TRUST_AURORA\X_TRUST_AURORA.exe'
if (!(Test-Path -LiteralPath $exe -PathType Leaf)) { throw 'Native EXE missing' }
function Invoke-Smoke([string]$Variable,[string]$Filename,[int]$Seconds) {
    $receipt = Join-Path $evidence $Filename
    [Environment]::SetEnvironmentVariable($Variable,$receipt,'Process')
    try {
        $proc = Start-Process -FilePath $exe -PassThru
        if (!$proc.WaitForExit($Seconds*1000)) { $proc.Kill(); throw "$Variable timed out" }
        if ($proc.ExitCode -ne 0 -or !(Test-Path -LiteralPath $receipt)) { throw "$Variable failed" }
    } finally { [Environment]::SetEnvironmentVariable($Variable,$null,'Process') }
}
Invoke-Smoke 'XTRUST_SMOKE_RECEIPT' 'NATIVE_SMOKE.json' 45
Invoke-Smoke 'XTRUST_WORKBENCH_RECEIPT' 'NATIVE_72_TAB_ACCESS.json' 90
$nav = Get-Content -Raw -LiteralPath (Join-Path $evidence 'NATIVE_72_TAB_ACCESS.json') | ConvertFrom-Json
if ($nav.qml_tabs_checked -ne 72 -or $nav.actual_qml_action_signal -ne 'BLOCKED') { throw '72-tab access navigation failed' }
[ordered]@{
    source_commit = $manifest.commit
    source_files_checked = $manifest.files.Count
    full_regression_exit_code = 0
    source_qml_47_route_exit_code = 0
    native_exe_sha256 = (Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash.ToLowerInvariant()
    native_72_tab_access = $nav.qml_tabs_checked
    physical_windows_acceptance = 'PENDING_USER'
    os_isolation = 'NOT_QUALIFIED_EXCLUDED_SCOPE'
    github_drive_sync = 'PENDING'
} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $evidence 'WINDOWS_AUTOMATED_STATUS.json') -Encoding UTF8
Copy-Item -LiteralPath (Join-Path (Split-Path -Parent $root) 'WINDOWS_PHYSICAL_ACCEPTANCE.md') -Destination $evidence
Remove-Item Env:QT_QPA_PLATFORM -ErrorAction SilentlyContinue
Write-Host "Automation finished. Evidence: $evidence" -ForegroundColor Green
Write-Host "Launch for physical testing: $exe" -ForegroundColor Cyan
Write-Host "Fill WINDOWS_PHYSICAL_ACCEPTANCE.md and return evidence; this is not final acceptance." -ForegroundColor Yellow
