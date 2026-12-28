# Set up the virtual environment (first run) and start NetFuse.
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot)
if (-not (Test-Path .venv)) {
    python -m venv .venv
    .\.venv\Scripts\python -m pip install -r requirements-dev.txt
    .\.venv\Scripts\python -m pip install -e .
}
.\.venv\Scripts\python -m netfuse
