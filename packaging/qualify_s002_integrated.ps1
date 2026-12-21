# One integrated qualification; no production authorization.
param([Parameter(Mandatory=$true)][string]$Evidence)
$ErrorActionPreference='Stop'
if (!(Test-Path -LiteralPath $Evidence -PathType Container)) { throw 'Evidence directory required' }
$iso=Join-Path $Evidence 'isolation'
New-Item -ItemType Directory -Path $iso | Out-Null
& (Join-Path $PSScriptRoot 'probe_s002_sandbox.ps1') -Evidence (Join-Path $iso 'preflight')
$pre=Get-Content -Raw -LiteralPath (Join-Path $iso 'preflight\SANDBOX_PREFLIGHT.json') | ConvertFrom-Json
if ($pre.status -eq 'REVIEW_REQUIRED') {
    & (Join-Path $PSScriptRoot 'launch_s002_synthetic.ps1') -Evidence (Join-Path $iso 'launch')
    Write-Host 'Close the synthetic Sandbox before proceeding. No real data.'
    Read-Host 'Press Enter after closing Sandbox' | Out-Null
}
$observations=[ordered]@{}
foreach ($id in @('ISO-01','ISO-02','ISO-03','ISO-04','ISO-05','ISO-06','ISO-07','ISO-08')) { $observations[$id]='NOT RUN' }
[ordered]@{status='BLOCKED';scientific_access='BLOCKED';observations=$observations;reason='Independent native isolation evidence required; launch is not proof'} | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $iso 'ISOLATION_STATUS.json') -Encoding UTF8
& (Join-Path $PSScriptRoot 'qualify_s002_windows.ps1') -Evidence $Evidence
