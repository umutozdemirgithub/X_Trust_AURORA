# Synthetic manual qualification only. No production data or authorization.
param([Parameter(Mandatory=$true)][string]$Evidence)
$ErrorActionPreference='Stop'
if (Test-Path -LiteralPath $Evidence) { throw 'Use a new evidence directory' }
New-Item -ItemType Directory -Path $Evidence | Out-Null
$receipt=Join-Path $Evidence 'SANDBOX_PREFLIGHT.json'
$result=[ordered]@{status='BLOCKED';scientific_access='BLOCKED';feature='UNKNOWN';launcher_present=$false;observations=@{};reason='Native isolation not verified'}
try {
    $feature=Get-WindowsOptionalFeature -Online -FeatureName Containers-DisposableClientVM
    $result.feature=$feature.State.ToString()
    $launcher=Join-Path $env:SystemRoot 'System32\WindowsSandbox.exe'
    $result.launcher_present=Test-Path -LiteralPath $launcher -PathType Leaf
    if ($result.feature -eq 'Enabled' -and $result.launcher_present) {
        $result.status='REVIEW_REQUIRED'
        $result.reason='Feature available only; ACL, mapped folders, network, token and cleanup require independent physical tests'
    }
} catch { $result.reason='Preflight failed: '+$_.Exception.Message }
finally { $result | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $receipt -Encoding UTF8 }
Write-Host "Preflight: $($result.status); scientific access BLOCKED"
