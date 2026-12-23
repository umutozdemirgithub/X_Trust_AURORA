param([Parameter(Mandatory=$true)][string]$Python)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $root
& $Python -m pip check
if ($LASTEXITCODE -ne 0) { throw 'Dependency check failed' }
& $Python -m PyInstaller --version
if ($LASTEXITCODE -ne 0) { throw 'Install the pinned packaging dependencies first' }
$previous = $ErrorActionPreference
try {
$ErrorActionPreference = 'Continue'
& $Python -m PyInstaller --noconfirm --clean --onedir --windowed --name X_TRUST_AURORA --paths src --add-data 'src/xtrust/ui/qml;xtrust/ui/qml' --collect-submodules xtrust.domain --hidden-import PySide6.QtCore --hidden-import PySide6.QtQuickControls2 --hidden-import PySide6.QtQml --hidden-import PySide6.QtQuick src/xtrust/__main__.py
$buildExit = $LASTEXITCODE
} finally { $ErrorActionPreference = $previous }
if ($buildExit -ne 0) { throw 'Build failed' }
$exe = Join-Path $root 'dist\X_TRUST_AURORA\X_TRUST_AURORA.exe'
if (!(Test-Path -LiteralPath $exe)) { throw 'EXE missing' }
Get-FileHash -LiteralPath $exe -Algorithm SHA256
