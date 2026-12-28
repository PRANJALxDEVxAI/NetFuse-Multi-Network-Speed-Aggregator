# Installation

Requires Windows 10/11 and Python 3.10+.

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -e .
netfuse
```

`scripts\build_windows.ps1` builds a standalone `.exe`.

The log and history live in `%APPDATA%\NetFuse`.
