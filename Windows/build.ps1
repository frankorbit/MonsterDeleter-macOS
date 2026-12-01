param([string]$DistDirectory = 'dist')
$ErrorActionPreference = 'Stop'
$pythonPath = Join-Path $PSScriptRoot '.venv/Scripts/python.exe'
$repoDir = Split-Path -Parent $PSScriptRoot
if (-not (Test-Path -LiteralPath $pythonPath)) {
    python -m venv (Join-Path $PSScriptRoot '.venv')
    if ($LASTEXITCODE -ne 0) { throw 'Failed to create Python virtual environment.' }
}
& $pythonPath -m pip install -r (Join-Path $PSScriptRoot 'requirements.txt')
if ($LASTEXITCODE -ne 0) { throw 'Failed to install dependencies.' }
& $pythonPath -c "import comtypes.client; comtypes.client.GetModule('UIAutomationCore.dll')"
if ($LASTEXITCODE -ne 0) { throw 'Failed to generate Windows UI Automation bindings.' }
& $pythonPath -m PyInstaller --noconfirm --clean --onefile --windowed --name NaiwaDeleter `
    --distpath (Join-Path $PSScriptRoot $DistDirectory) `
    --workpath (Join-Path $PSScriptRoot 'build') `
    --specpath $PSScriptRoot `
    --add-data "$(Join-Path $repoDir 'Resources/Naiwa');Resources/Naiwa" `
    --add-data "$(Join-Path $repoDir 'Resources/NaiwaStatus.png');Resources" `
    --add-data "$(Join-Path $repoDir 'Resources/Naiwa.ico');Resources" `
    --icon (Join-Path $repoDir 'Resources/Naiwa.ico') `
    --add-data "$(Join-Path $repoDir 'THIRD_PARTY_NOTICES.md');." `
    --add-data "$(Join-Path $repoDir 'LICENSE');." `
    --hidden-import send2trash.win.modern --hidden-import comtypes.gen.UIAutomationClient (Join-Path $PSScriptRoot 'main.py')
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller build failed.' }
Write-Output (Join-Path (Join-Path $PSScriptRoot $DistDirectory) 'NaiwaDeleter.exe')
