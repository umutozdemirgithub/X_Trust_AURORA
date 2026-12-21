# Run inside the synthetic Sandbox only. Observations are not an attestation.
$ErrorActionPreference='Stop'
$inputFile='C:\XTrustInput\probe.bin'
$outputFile='C:\XTrustOutput\guest-observation.json'
if (!(Test-Path -LiteralPath $inputFile -PathType Leaf)) { throw 'Synthetic input missing' }
if (Test-Path -LiteralPath $outputFile) { throw 'Output already exists' }
$read=$false; $readonly=$false; $digest=$null
try { $digest=(Get-FileHash -LiteralPath $inputFile -Algorithm SHA256).Hash.ToLowerInvariant(); $read=$true } catch {}
try { [IO.File]::WriteAllText('C:\XTrustInput\write-probe.txt','synthetic') } catch { $readonly=$true }
$result=[ordered]@{schema=1;purpose='SYNTHETIC_ONLY';input_sha256=$digest;approved_input_read=$read;input_write_denied=$readonly;guest_identity=[Environment]::UserName;scientific_access='BLOCKED'}
$result | ConvertTo-Json -Depth 3 | Set-Content -LiteralPath $outputFile -Encoding UTF8
Write-Host 'Guest observation written. Close Sandbox. No isolation certification.'
