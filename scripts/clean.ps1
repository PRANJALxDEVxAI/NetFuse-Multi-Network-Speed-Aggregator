# Remove build output and caches.
Set-Location (Split-Path $PSScriptRoot)
Remove-Item -Recurse -Force build, dist, *.spec, .pytest_cache -ErrorAction SilentlyContinue
Get-ChildItem -Recurse -Directory -Filter __pycache__ | Remove-Item -Recurse -Force
