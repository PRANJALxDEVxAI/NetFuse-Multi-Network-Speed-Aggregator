import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]


def app_data_dir() -> Path:
    """Folder for the log file and download history."""
    base = os.environ.get("NETFUSE_HOME")
    if not base:
        appdata = os.environ.get("APPDATA")
        base = Path(appdata) / "NetFuse" if appdata else Path.home() / ".netfuse"
    path = Path(base)
    path.mkdir(parents=True, exist_ok=True)
    return path


def default_download_dir() -> Path:
    return Path.home() / "Downloads"
