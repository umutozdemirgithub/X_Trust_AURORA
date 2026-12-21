param([switch]$RunIsolationV2,[switch]$RunIsolationV3,[switch]$RunIsolationV4,[switch]$SyncGitHub)
# PowerShell 5.1 - run only from the freshly extracted candidate package.
$ErrorActionPreference='Stop'
$m=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'MANIFEST.json') -Raw | ConvertFrom-Json
$bundle=Join-Path $PSScriptRoot 'SOURCE.bundle'
$aclHelper=Join-Path $PSScriptRoot 's002_private_acl.ps1'
if ((Get-FileHash -LiteralPath $aclHelper -Algorithm SHA256).Hash.ToLowerInvariant() -ne $m.acl_helper_sha256) { throw 'ACL helper SHA-256 mismatch' }
. $aclHelper
if ((Get-FileHash -LiteralPath $bundle -Algorithm SHA256).Hash.ToLowerInvariant() -ne $m.bundle_sha256) { throw 'Bundle SHA-256 mismatch' }
$stamp=Get-Date -Format 'yyyyMMdd_HHmmss_fff'
$base=Join-Path $env:TEMP ('X_TRUST_S002_FINAL_'+$stamp)
New-XTrustPrivateDirectory -Path $base
$repo=Join-Path $base 'repo'
$evidence=Join-Path $base 'evidence'
New-Item -ItemType Directory -Path $evidence | Out-Null
& git clone --branch $m.branch -- $bundle $repo
if ($LASTEXITCODE -ne 0) { throw 'Candidate clone failed' }
$commit=(& git -C $repo rev-parse HEAD).Trim()
$tree=(& git -C $repo rev-parse 'HEAD^{tree}').Trim()
if ($commit -ne $m.candidate_commit -or $tree -ne $m.candidate_tree) { throw 'Commit/tree mismatch' }
& git -C $repo fsck --full
if ($LASTEXITCODE -ne 0) { throw 'Git integrity failed' }
& git -C $repo merge-base --is-ancestor $m.baseline_commit HEAD
if ($LASTEXITCODE -ne 0) { throw 'Baseline ancestry failed' }
$runner=Join-Path $repo 'packaging\accept_s002_final.ps1'
& powershell.exe -NoProfile -ExecutionPolicy Bypass -File $runner -Evidence $evidence
$rc=$LASTEXITCODE
if ($rc -eq 0 -and $RunIsolationV2) {
    $iso=Join-Path $evidence 'isolation_v2'
    $isoRunner=Join-Path $repo 'packaging\run_s002_isolation_v2.ps1'
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $isoRunner -Evidence $iso
    $isoExit=$LASTEXITCODE
    [ordered]@{manual_probe_exit=$isoExit; native_isolation_verified=$false; scientific_access='BLOCKED'} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $evidence 'ISOLATION_V2_STATUS.json') -Encoding UTF8
    if ($isoExit -ne 0) { $rc=$isoExit }
}
# Explicit opt-in: source-only push to a dedicated branch, never force or main.
if ($SyncGitHub -and $rc -eq 0) {
    $remote='https://github.com/umutozdemirgithub/X_Trust_FINAL.git'
    $ref='refs/heads/s002-v22-integration-security-candidate'
    $sync=[ordered]@{remote=$remote;ref=$ref;expected_commit=$commit;status='NOT_VERIFIED';remote_commit=$null}
    try {
        & git -C $repo push $remote "HEAD:$ref"
        if ($LASTEXITCODE -ne 0) { throw 'GitHub push failed; no force used' }
        $observed=@(& git -C $repo ls-remote --exit-code $remote $ref)
        if ($LASTEXITCODE -ne 0 -or $observed.Count -ne 1) { throw 'GitHub readback failed' }
        $sync.remote_commit=($observed[0] -split '\s+')[0]
        if ($sync.remote_commit -ne $commit) { throw 'GitHub commit mismatch' }
        $sync.status='VERIFIED'
    } catch { $sync.status='NOT_VERIFIED'; $sync['reason']=$_.Exception.Message }
    $sync | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $evidence 'GITHUB_SYNC.json') -Encoding UTF8
}
# Separate optional observation after automated acceptance and source sync.
if ($rc -eq 0 -and $RunIsolationV3) {
    $iso=Join-Path $evidence 'isolation_v3'
    $exeHash=Get-Content -Raw -LiteralPath (Join-Path $evidence 'EXE_HASH.json') | ConvertFrom-Json
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $repo 'packaging\run_s002_isolation_v3.ps1') -Evidence $iso -ExpectedExe $exeHash.Hash
    $isoExit=$LASTEXITCODE
    [ordered]@{manual_probe_exit=$isoExit;native_isolation_verified=$false;scientific_access='BLOCKED'} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $evidence 'ISOLATION_V3_STATUS.json') -Encoding UTF8
    if ($isoExit -ne 0) { $rc=$isoExit }
}
if ($rc -eq 0 -and $RunIsolationV4) {
    $iso=Join-Path $evidence 'isolation_v4'
    $exeHash=Get-Content -Raw -LiteralPath (Join-Path $evidence 'EXE_HASH.json') | ConvertFrom-Json
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $repo 'packaging\run_s002_isolation_v4.ps1') -Evidence $iso -ExpectedExe $exeHash.Hash
    $isoExit=$LASTEXITCODE
    [ordered]@{manual_probe_exit=$isoExit;native_isolation_verified=$false;scientific_access='BLOCKED'} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $evidence 'ISOLATION_V4_STATUS.json') -Encoding UTF8
    if ($isoExit -ne 0) { $rc=$isoExit }
}
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'MANIFEST.json') -Destination $evidence
$out=Join-Path $env:USERPROFILE ('Downloads\X_TRUST_S002_FINAL_ACCEPTANCE_'+$stamp+'.zip')
Compress-Archive -Path (Join-Path $evidence '*') -DestinationPath $out
Get-FileHash -LiteralPath $out -Algorithm SHA256
Write-Host "Evidence: $out"
Write-Host 'Final release remains pending independent Windows physical/security acceptance.'
exit $rc
