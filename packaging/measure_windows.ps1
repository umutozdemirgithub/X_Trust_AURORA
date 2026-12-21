param([Parameter(Mandatory=$true)][string]$Exe,[Parameter(Mandatory=$true)][string]$Evidence)
$ErrorActionPreference='Stop'
New-Item -ItemType Directory -Force -Path $Evidence | Out-Null
$receipt=Join-Path $Evidence 'PERFORMANCE_SMOKE.json'
Remove-Item -LiteralPath $receipt -ErrorAction SilentlyContinue
$env:XTRUST_SMOKE_RECEIPT=$receipt
$clock=[Diagnostics.Stopwatch]::StartNew()
try {
    $p=Start-Process -FilePath $Exe -PassThru
    if (!$p.WaitForExit(30000)) { $p.Kill(); throw 'Startup timeout' }
    $clock.Stop()
    if ($p.ExitCode -ne 0 -or !(Test-Path $receipt)) { throw 'Smoke failed' }
} finally { Remove-Item Env:XTRUST_SMOKE_RECEIPT -ErrorAction SilentlyContinue }
$smoke=Get-Content -LiteralPath $receipt -Raw | ConvertFrom-Json
[ordered]@{launch_to_exit_seconds=$clock.Elapsed.TotalSeconds;internal_startup_seconds=$smoke.startup_seconds;startup_target_seconds=5;launch_to_exit_within_target=($clock.Elapsed.TotalSeconds -le 5);cold_cache_verified=$false} | ConvertTo-Json | Set-Content (Join-Path $Evidence 'STARTUP.json') -Encoding UTF8
Write-Host 'Perform physical checks in the EXE; close after at least 60 seconds.'
$p=Start-Process -FilePath $Exe -PassThru
$clock.Restart()
$samples=@()
$previousCpu=0
$previousTime=0
while (!$p.HasExited) {
    try {
        $p.Refresh()
        $elapsed=$clock.Elapsed.TotalSeconds
        $cpu=$p.TotalProcessorTime.TotalSeconds
        $samples += [pscustomobject]@{elapsed_seconds=$elapsed;working_set_mib=$p.WorkingSet64/1MB;private_mib=$p.PrivateMemorySize64/1MB;cpu_single_core_percent=100*($cpu-$previousCpu)/[Math]::Max(0.001,($elapsed-$previousTime))}
        $previousCpu=$cpu
        $previousTime=$elapsed
    } catch { if (!$p.HasExited) { throw } }
    Start-Sleep -Milliseconds 1000
}
$samples | Export-Csv (Join-Path $Evidence 'PERFORMANCE.csv') -NoTypeInformation -Encoding UTF8
[ordered]@{exit_code=$p.ExitCode;sample_count=$samples.Count;duration_seconds=$clock.Elapsed.TotalSeconds;scope='GUI process only';physical_acceptance='PENDING';ui_latency='NOT RUN';worker_security='OPEN'} | ConvertTo-Json | Set-Content (Join-Path $Evidence 'PERFORMANCE_STATUS.json') -Encoding UTF8
if ($p.ExitCode -ne 0 -or $samples.Count -lt 60) { throw 'Performance session incomplete' }
