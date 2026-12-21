param(
    [Parameter(Mandatory=$true)][string]$Evidence,
    [switch]$SkipDependencies
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $root
New-Item -ItemType Directory -Force -Path $Evidence | Out-Null
$env:PYTHONUTF8='1'
$env:PYTHONIOENCODING='utf-8'
$env:PYTHONPATH=Join-Path $root 'src'
$py = Join-Path $root '.venv\Scripts\python.exe'
if (!(Test-Path -LiteralPath $py)) {
    & py.exe -3.11 -m venv (Join-Path $root '.venv')
    if ($LASTEXITCODE -ne 0) { throw 'Python 3.11 venv creation failed' }
}
if (!$SkipDependencies) {
    & $py -m pip install --disable-pip-version-check --no-input -r (Join-Path $root 'requirements-native.lock') -r (Join-Path $root 'packaging\requirements-build.in') 'psutil>=6,<9'
    if ($LASTEXITCODE -ne 0) { throw 'Dependencies unavailable; qualification BLOCKED, not PASS' }
}
& $py -m pip check
if ($LASTEXITCODE -ne 0) { throw 'Dependency consistency failed' }
& $py -m pip freeze | Set-Content (Join-Path $Evidence 'DEPENDENCIES.txt') -Encoding UTF8
[ordered]@{
    generated_utc=(Get-Date).ToUniversalTime().ToString('o')
    os=[Environment]::OSVersion.VersionString
    ps_version=$PSVersionTable.PSVersion.ToString()
    python=(& $py --version 2>&1 | Out-String).Trim()
    source_root=$root
    stage='S001-D HF02 R02 CANDIDATE'
    physical_acceptance='PENDING'
} | ConvertTo-Json | Set-Content (Join-Path $Evidence 'BUILD_ENVIRONMENT.json') -Encoding UTF8

# Full inherited and new regression. No historical PASS reuse.
& (Join-Path $PSScriptRoot 'qualify_windows.ps1') -Python $py -Evidence $Evidence
if ($LASTEXITCODE -ne 0) { throw 'Windows integration qualification failed' }

$exe=Join-Path $root 'dist\X_TRUST_AURORA\X_TRUST_AURORA.exe'
$frameReceipt=Join-Path $Evidence 'UI_FRAME_PROXY.json'
$env:XTRUST_UI_FRAME_RECEIPT=$frameReceipt
try {
    $p=Start-Process -FilePath $exe -PassThru
    if (!$p.WaitForExit(30000)) { $p.Kill(); throw 'Frame probe timeout' }
    if (($p.ExitCode -ne 0) -or !(Test-Path -LiteralPath $frameReceipt)) { throw 'Frame probe did not generate receipt' }
} finally { Remove-Item Env:XTRUST_UI_FRAME_RECEIPT -ErrorAction SilentlyContinue }

# Capture screen and DPI in current real session. Do not claim all 16 combinations tested.
$screenReceipt=Get-Content -Raw -LiteralPath (Join-Path $Evidence 'SMOKE.json') | ConvertFrom-Json
[ordered]@{
    measured_utc=(Get-Date).ToUniversalTime().ToString('o')
    current_width=$screenReceipt.width
    current_height=$screenReceipt.height
    current_logical_dpi=$screenReceipt.logical_dpi
    current_device_pixel_ratio=$screenReceipt.device_pixel_ratio
    required_resolutions=@('1366x768','1920x1080','2560x1440','3840x2160')
    required_scaling=@('100%','125%','150%','200%')
    matrix_completion='PENDING physical test across supported hardware'
} | ConvertTo-Json -Depth 5 | Set-Content (Join-Path $Evidence 'DPI_MATRIX.json') -Encoding UTF8

& (Join-Path $PSScriptRoot 'measure_windows.ps1') -Exe $exe -Evidence $Evidence
if ($LASTEXITCODE -ne 0) { throw 'Physical performance session incomplete' }

$checklist = @'
# S001-D HF02 R02 COMBINED PHYSICAL ACCEPTANCE · USER INPUT REQUIRED

Candidate commit: use COMMIT.txt and EXE_HASH.json; remote publication remains separate.
Record PASS / FAIL / BLOCKED separately for every item. Do not mark PASS by default.

| ID | Physical scenario | Result | Notes / screenshot |
|---|---|---|---|
| C01 | Typography, spacing, controls, token consistency | PENDING | |
| C02 | Dark Midnight visual, contrast, focus | PENDING | |
| C02-L | Light Crystal visual, contrast, focus | PENDING | |
| C03 | Aurora always active and reduced-motion | PENDING | |
| C04 | Six sidebar groups and 16 modules | PENDING | |
| C05 | Mode switching and header controls | PENDING | |
| C06 | Dashboard KPI empty states and honest status | PENDING | |
| C07 | G01-G07 all NOT RUN without validated project | PENDING | |
| C08 | Graph/table/donut truthful empty states | PENDING | |
| C09 | CPU/RAM real host readings, GPU N/A if unavailable | PENDING | |
| C10 | Resize/fullscreen, 1366x768 to 4K, DPI matrix | PENDING | |
| C11 | Keyboard/Tab/focus, tooltips and readable controls | PENDING | |
| C12 | 60s stability, close/reopen, smoke, EXE, p95 | PENDING | |

The generated UI frame proxy is not a substitute for physical click-to-paint p95 ≤150ms.
Acceptance is not automatic and requires explicit user approval tied to commit and SHA256.
'@
$checklist += @'

| D01 | Create/open/close project | PENDING | |
| D02 | Save metadata and reopen after app restart | PENDING | |
| D03 | Restore earlier revision as new revision | PENDING | |
| D04 | Mode restored; gates remain NOT RUN | PENDING | |
| D05 | Invalid empty name rejected | PENDING | |
| D06 | Type unsaved name, close EXE, reopen: draft recovered, saved revision unchanged | PENDING | |
| D07 | With pending draft, switch modes: draft preserved and mode recovered | PENDING | |
| D08 | Save draft then reopen: committed name restored, draft cleared | PENDING | |
| D09 | Discard draft; restore old revision; new revision appears | PENDING | |
| D10 | Close/open another project: drafts isolated by project | PENDING | |
| D11 | Project selectors, status and name field readable in both themes; narrow layout | PENDING | |
| D12 | Click G01 after project open: Data Hub opens; all gates NOT RUN | PENDING | |
| D13 | Advisor explains Automatic/Smart Guided/Expert without fabricated evidence | PENDING | |
'@
$checklist | Set-Content (Join-Path $Evidence 'ACCEPTANCE_CHECKLIST.md') -Encoding UTF8
$risks=@'
# OPEN RISKS — never auto-close
- S001-C: full DPI/display matrix and verified physical click-to-paint p95 <=150 ms pending.
- S001-C: authentic graph/table export SVG/PDF and source-provenance integration pending.
- S001-D: single-editor draft policy; simultaneous draft edits on same base are not isolated. Full project/scientific DAG association and scientific execution not implemented.
- S001-C: final visual design quality >=9.8 not independently rated.
- S001-E/F: R02 OS isolation before scientific data access; cancellation latency; cold-cache startup; clean second-PC restore; independent Drive byte verification; binary archive verification.
- S002-S006: R04 scientific engine qualification.
'@
$risks | Set-Content (Join-Path $Evidence 'OPEN_RISKS.md') -Encoding UTF8
[ordered]@{status='CANDIDATE';physical='PENDING';risk_closure='NONE';user_approval_required=$true;stage='S001-D';measured_proxy=$true} | ConvertTo-Json | Set-Content (Join-Path $Evidence 'QUALIFICATION_SUMMARY.json') -Encoding UTF8
$zip=Join-Path (Split-Path $Evidence -Parent) 'X_TRUST_S001D_HF02_R02_EVIDENCE.zip'
if (Test-Path -LiteralPath $zip) { throw 'Evidence ZIP exists; refuses overwrite' }
Compress-Archive -Path (Join-Path $Evidence '*') -DestinationPath $zip -CompressionLevel Optimal
Get-FileHash -LiteralPath $zip -Algorithm SHA256 | ConvertTo-Json | Set-Content ($zip + '.sha256.json') -Encoding UTF8
Write-Host "CANDIDATE evidence: $zip" -ForegroundColor Cyan
Write-Host 'Physical checklist remains PENDING; user approval required.' -ForegroundColor Yellow
