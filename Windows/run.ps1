$ErrorActionPreference = 'Stop'
$projectDir = $PSScriptRoot
$pythonPath = Join-Path $projectDir '.venv/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $pythonPath)) {
    python -m venv (Join-Path $projectDir '.venv')
    if ($LASTEXITCODE -ne 0) { throw 'Failed to create Python virtual environment.' }
}
& $pythonPath -c 'import PyQt6; import send2trash.win.modern; import comtypes'
if ($LASTEXITCODE -ne 0) {
    & $pythonPath -m pip install -r (Join-Path $projectDir 'requirements.txt')
    if ($LASTEXITCODE -ne 0) { throw 'Failed to install dependencies.' }
}
& $pythonPath -c "import comtypes.client; comtypes.client.GetModule('UIAutomationCore.dll')"
if ($LASTEXITCODE -ne 0) { throw 'Failed to initialize Windows UI Automation.' }
& $pythonPath (Join-Path $projectDir 'main.py') @args
exit $LASTEXITCODE
