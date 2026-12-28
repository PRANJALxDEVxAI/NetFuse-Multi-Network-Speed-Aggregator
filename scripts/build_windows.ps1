# Build dist\NetFuse\NetFuse.exe. Run run_dev.ps1 once first.
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot)
.\.venv\Scripts\pyinstaller --noconfirm --windowed --name NetFuse --paths src src\netfuse\__main__.py
