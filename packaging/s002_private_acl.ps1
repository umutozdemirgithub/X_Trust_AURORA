# Windows PowerShell 5.1. Host-only private synthetic acceptance workspace.
# This is not an OS isolation or restricted-token attestation.
function Get-XTrustTrustedSids {
    $identity = [System.Security.Principal.WindowsIdentity]::GetCurrent()
    try {
        @($identity.User.Value, 'S-1-5-18', 'S-1-5-32-544') | Select-Object -Unique
    } finally { $identity.Dispose() }
}

function Assert-XTrustPrivateEntry {
    param([Parameter(Mandatory=$true)][string]$Path, [switch]$ProtectedRoot)
    $item = Get-Item -LiteralPath $Path -Force -ErrorAction Stop
    if ($item.Attributes -band [System.IO.FileAttributes]::ReparsePoint) {
        throw 'Reparse point in private workspace'
    }
    $acl = Get-Acl -LiteralPath $Path -ErrorAction Stop
    $trusted = @(Get-XTrustTrustedSids)
    $owner = $acl.GetOwner([System.Security.Principal.SecurityIdentifier]).Value
    if ($owner -notin $trusted) { throw 'Untrusted workspace owner' }
    if ($ProtectedRoot -and (!$item.PSIsContainer -or !$acl.AreAccessRulesProtected)) {
        throw 'Private root must have a protected directory DACL'
    }
    $rules = @($acl.GetAccessRules($true, $true, [System.Security.Principal.SecurityIdentifier]))
    if (!$rules.Count) { throw 'Workspace ACL has no rules' }
    foreach ($rule in $rules) {
        if ($rule.IdentityReference.Value -notin $trusted -or
            $rule.AccessControlType -ne [System.Security.AccessControl.AccessControlType]::Allow) {
            throw 'Unexpected workspace access rule'
        }
    }
}

function New-XTrustPrivateDirectory {
    param([Parameter(Mandatory=$true)][string]$Path)
    if (Test-Path -LiteralPath $Path) { throw 'Private root already exists' }
    $parent = Get-Item -LiteralPath (Split-Path -Parent $Path) -Force -ErrorAction Stop
    if (!$parent.PSIsContainer -or ($parent.Attributes -band [System.IO.FileAttributes]::ReparsePoint)) {
        throw 'Invalid private workspace parent'
    }
    $acl = New-Object System.Security.AccessControl.DirectorySecurity
    $acl.SetAccessRuleProtection($true, $false)
    $inherit = [System.Security.AccessControl.InheritanceFlags]'ContainerInherit, ObjectInherit'
    foreach ($value in @(Get-XTrustTrustedSids)) {
        $sid = [System.Security.Principal.SecurityIdentifier]::new($value)
        $rule = [System.Security.AccessControl.FileSystemAccessRule]::new(
            $sid, [System.Security.AccessControl.FileSystemRights]::FullControl,
            $inherit, [System.Security.AccessControl.PropagationFlags]::None,
            [System.Security.AccessControl.AccessControlType]::Allow)
        $acl.AddAccessRule($rule)
    }
    # Apply ACL during creation, not after populating sensitive files.
    [System.IO.Directory]::CreateDirectory($Path, $acl) | Out-Null
    Assert-XTrustPrivateEntry -Path $Path -ProtectedRoot
}

function Assert-XTrustPrivateTree {
    param([Parameter(Mandatory=$true)][string]$Path)
    $pending = New-Object 'System.Collections.Generic.Stack[string]'
    $pending.Push($Path)
    $count = 0
    while ($pending.Count) {
        $next = $pending.Pop()
        Assert-XTrustPrivateEntry -Path $next
        $item = Get-Item -LiteralPath $next -Force -ErrorAction Stop
        $count++
        if ($count -gt 30000) { throw 'ACL audit entry budget exceeded' }
        if ($count % 250 -eq 0) { Write-Host "ACL entries checked: $count" }
        if ($item.PSIsContainer) {
            foreach ($child in @(Get-ChildItem -LiteralPath $next -Force -ErrorAction Stop)) {
                $pending.Push($child.FullName)
            }
        }
    }
    return $count
}
