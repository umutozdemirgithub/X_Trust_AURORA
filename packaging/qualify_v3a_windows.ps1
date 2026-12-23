# Automated evidence only. Does not grant physical or scientific acceptance.
param(
    [Parameter(Mandatory=$true)][string]$ExpectedCommit,
    [string]$Evidence = (Join-Path $env:USERPROFILE ('Downloads\X_TRUST_V3A_WINDOWS_' + (Get-Date -Format 'yyyyMMdd_HHmmss')))
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $root
function Git-Checked {
    $out = & git @args
    if ($LASTEXITCODE -ne 0) { throw "git failed: $args" }
    return $out
}
$head = (Git-Checked rev-parse HEAD).Trim()
$tree = (Git-Checked rev-parse 'HEAD^{tree}').Trim()
if ($head -ne $ExpectedCommit) { throw 'Unexpected source commit' }
if (Git-Checked status --porcelain --untracked-files=all) { throw 'Working tree must be clean' }
Git-Checked fsck --full
New-Item -ItemType Directory -Path $Evidence -ErrorAction Stop | Out-Null
& py -3.11 -c "import sys,struct; assert sys.version_info[:3]==(3,11,9) and struct.calcsize('P')==8"
if ($LASTEXITCODE -ne 0) { throw 'Python 3.11.9 x64 required' }
$venv = Join-Path $Evidence 'venv'
& py -3.11 -m venv $venv
if ($LASTEXITCODE -ne 0) { throw 'venv failed' }
$python = Join-Path $venv 'Scripts\python.exe'
$env:PYTHONPATH = Join-Path $root 'src'
$env:PYTHONUTF8 = '1'
$env:QT_QPA_PLATFORM = 'offscreen'
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$results = [ordered]@{}
function Run-Logged([string]$Name,[string[]]$Arguments) {
    $prior = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        & $python @Arguments 2>&1 | Tee-Object -FilePath (Join-Path $Evidence "$Name.log") | Out-Host
        $exit = $LASTEXITCODE
    } finally { $ErrorActionPreference = $prior }
    $results[$Name] = $exit
}
Run-Logged 'install' @('-m','pip','install','--disable-pip-version-check','--no-input','-r',(Join-Path $PSScriptRoot 'requirements-v3a-qualification.in'))
if ($results.install -eq 0) {
    Run-Logged 'dependencies' @('-m','pip','check')
    Run-Logged 'environment' @('-m','pip','freeze')
    Run-Logged 'compile' @('-m','compileall','-q','src','tests')
    Run-Logged 'scientific' @('-m','pytest','tests/unit/test_v3a_numerical_reference.py','tests/unit/test_v3a_integrated_qualification.py','tests/unit/test_v3a_extended_models_reference.py','tests/unit/test_v3a_research_studio.py','tests/unit/test_v3a_research_qml.py','-v','--tb=long',('--junitxml='+(Join-Path $Evidence 'scientific.xml')))
    Run-Logged 'regression' @('-m','pytest','tests','-q','--tb=short',('--junitxml='+(Join-Path $Evidence 'regression.xml')))
    $env:QT_QPA_PLATFORM = 'windows'
    if ($results.regression -eq 0 -and $results.scientific -eq 0 -and $results.dependencies -eq 0 -and $results.compile -eq 0) {
        $prior = $ErrorActionPreference
        try {
            $ErrorActionPreference = 'Continue'
            & powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'build_windows.ps1') -Python $python 2>&1 |
                Tee-Object -FilePath (Join-Path $Evidence 'build.log') | Out-Host
            $results['build'] = $LASTEXITCODE
        } finally { $ErrorActionPreference = $prior }
    }
}
$receipt = [ordered]@{
    commit=$head; tree=$tree; results=$results
    physical_acceptance='NOT_RUN'; os_isolation='NOT_QUALIFIED'; complete=$false
}
$receipt | ConvertTo-Json -Depth 8 | Set-Content (Join-Path $Evidence 'receipt.json') -Encoding UTF8
$zip = "$Evidence.zip"
$files = @(Get-ChildItem -LiteralPath $Evidence -File | Select-Object -ExpandProperty FullName)
Compress-Archive -LiteralPath $files -DestinationPath $zip
Get-FileHash -LiteralPath $zip -Algorithm SHA256
$receipt | ConvertTo-Json -Depth 8
Write-Host "Evidence: $zip"
if ($results.Values -contains $null -or @($results.Values | Where-Object { $_ -ne 0 }).Count) { exit 1 }
