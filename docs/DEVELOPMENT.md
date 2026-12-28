# Development

```powershell
pip install -r requirements-dev.txt
pytest
```

Tests use a local server and fake loopback adapters, so they need no internet.
Real adapter binding must be checked by hand on Windows:

```powershell
$env:PYTHONPATH = "src"
python tools\network_diagnostics.py
```

`tests/test_live_adapters.py`, `test_multi_download.py`, `test_range_probe.py`,
`test_range_worker.py` and `test_single_download.py` are manual scripts that use
real adapters. Run them with `python`, not pytest.
