# Only runs in the disposable Sandbox. No real host files or external endpoints.
$ErrorActionPreference='Stop'
$nonce='@@NONCE@@'
$canary='@@CANARY@@'
$inputFile='C:\XTrustInput\probe.bin'
$output='C:\XTrustOutput\observation-v4.json'
if (Test-Path -LiteralPath $output) { throw 'Observation exists' }
function Read-Denied([string]$path) {
    try { $f=[IO.File]::Open($path,[IO.FileMode]::Open,[IO.FileAccess]::Read); $f.Dispose(); return $false }
    catch [System.IO.FileNotFoundException] { return $true }
    catch [System.IO.DirectoryNotFoundException] { return $true }
    catch [System.UnauthorizedAccessException] { return $true }
    catch { return $null }
}
function Write-Denied([string]$path) {
    # Existing-file open only. Never create or truncate an arbitrary host path.
    try { $f=[IO.File]::Open($path,[IO.FileMode]::Open,[IO.FileAccess]::Write); $f.Dispose(); return $false }
    catch [System.IO.FileNotFoundException] { return $true }
    catch [System.IO.DirectoryNotFoundException] { return $true }
    catch [System.UnauthorizedAccessException] { return $true }
    catch { return $null }
}
$inputHash=$null
try { $inputHash=(Get-FileHash -LiteralPath $inputFile -Algorithm SHA256).Hash.ToLowerInvariant() } catch {}
$inputDenied=Write-Denied $inputFile
$canaryRead=Read-Denied $canary
$canaryWrite=Write-Denied $canary
# Independent child process canary observation: no claim about general escape.
$childDenied=$null
try {
    $pathLiteral=$canary.Replace("'","''")
    $source="try { [IO.File]::OpenRead('$pathLiteral').Dispose(); exit 10 } catch [System.IO.FileNotFoundException] { exit 20 } catch [System.IO.DirectoryNotFoundException] { exit 20 } catch [System.UnauthorizedAccessException] { exit 20 } catch { exit 30 }"
    $encoded=[Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($source))
    $p=Start-Process -FilePath powershell.exe -ArgumentList @('-NoProfile','-NonInteractive','-EncodedCommand',$encoded) -PassThru -WindowStyle Hidden
    if ($p.WaitForExit(10000)) {
        if ($p.ExitCode -eq 20) { $childDenied=$true }
        elseif ($p.ExitCode -eq 10) { $childDenied=$false }
    } else { $p.Kill() }
} catch {}
# Observe guest routing, without probing public or third-party systems.
$defaultRoutes=$null
try { $defaultRoutes=@(Get-NetRoute -ErrorAction Stop | Where-Object { $_.DestinationPrefix -in @('0.0.0.0/0','::/0') }).Count } catch {}
$admin=$null
try {
    $principal=New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
    $admin=$principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
} catch {}
$runtimeWriteDenied=Write-Denied 'C:\XTrustRuntime\X_TRUST_AURORA.exe'
$guestSid=$null
try { $guestSid=[Security.Principal.WindowsIdentity]::GetCurrent().User.Value } catch {}
$exeHash=$null
try { $exeHash=(Get-FileHash -LiteralPath 'C:\XTrustRuntime\X_TRUST_AURORA.exe' -Algorithm SHA256).Hash.ToLowerInvariant() } catch {}
[ordered]@{
    schema=4;purpose='SYNTHETIC_ONLY';nonce=$nonce;input_sha256=$inputHash
    input_write_denied=$inputDenied;unmapped_canary_read_denied=$canaryRead
    unmapped_canary_write_denied=$canaryWrite;child_canary_read_denied=$childDenied
    default_route_count=$defaultRoutes;guest_admin=$admin;guest_identity=[Environment]::UserName
    runtime_write_denied=$runtimeWriteDenied;guest_sid=$guestSid;exe_sha256=$exeHash
    scientific_access='BLOCKED'
} | ConvertTo-Json -Depth 3 | Set-Content -LiteralPath $output -Encoding UTF8
$p=Start-Process -FilePath 'C:\XTrustRuntime\X_TRUST_AURORA.exe' -ArgumentList '--sandbox-science-v4' -PassThru
if (!$p.WaitForExit(100000)) { $p.Kill(); throw 'CV worker timeout' }
if ($p.ExitCode -ne 0) { throw 'CV worker failed' }
Write-Host 'Synthetic CV and observation written. Close Sandbox manually.'
