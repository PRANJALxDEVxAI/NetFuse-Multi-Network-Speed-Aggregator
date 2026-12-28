import json
from dataclasses import dataclass, fields
from enum import Enum

from netfuse.utils.paths import PROJECT_ROOT, default_download_dir


class Status(str, Enum):
    IDLE = "idle"
    STARTING = "starting"
    DOWNLOADING = "downloading"
    PAUSING = "pausing"
    PAUSED = "paused"
    COMPLETED = "completed"
    ERROR = "error"

    @property
    def busy(self) -> bool:
        return self in (Status.STARTING, Status.DOWNLOADING, Status.PAUSING)


@dataclass
class AppConfig:
    download_dir: str = ""
    turbo_connections: int = 64
    timeout_seconds: int = 30

    @classmethod
    def load(cls, path=PROJECT_ROOT / "config" / "default_config.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = {}
        known = {f.name for f in fields(cls)}
        config = cls(**{k: v for k, v in data.items() if k in known})
        config.download_dir = config.download_dir or str(default_download_dir())
        return config
