# Disposable Windows-only acceptance test. Never modifies existing ACLs.
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 's002_private_acl.ps1')
$root=Join-Path $env:TEMP ('xtrust-acl-test-'+[Guid]::NewGuid().ToString('N'))
New-XTrustPrivateDirectory -Path $root
try {
    $child=Join-Path $root 'child'
    New-Item -ItemType Directory -Path $child | Out-Null
    Set-Content -LiteralPath (Join-Path $child 'probe.txt') -Value 'SYNTHETIC_ONLY'
    if ((Assert-XTrustPrivateTree -Path $root) -ne 3) { throw 'Tree count mismatch' }
    $acl=Get-Acl -LiteralPath $child
    $everyone=[System.Security.Principal.SecurityIdentifier]::new('S-1-1-0')
    $rule=[System.Security.AccessControl.FileSystemAccessRule]::new(
        $everyone,[System.Security.AccessControl.FileSystemRights]::ReadAndExecute,
        [System.Security.AccessControl.AccessControlType]::Allow)
    $acl.AddAccessRule($rule)
    Set-Acl -LiteralPath $child -AclObject $acl
    $rejected=$false
    try { Assert-XTrustPrivateTree -Path $root | Out-Null }
    catch { if ($_.Exception.Message -eq 'Unexpected workspace access rule') { $rejected=$true } else { throw } }
    if (!$rejected) { throw 'Unknown SID was not rejected' }
    Write-Output 'PASS: private ACL inheritance, recursive audit, unexpected SID rejection'
} finally {
    Remove-Item -LiteralPath $root -Recurse -Force
}
