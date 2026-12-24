
from dataclasses import dataclass
from typing import Optional


@dataclass
class AdapterInfo:
    name: str
    is_up: bool
    speed_mbps: int
    mtu: int
    ipv4: Optional[str] = None
    ipv6: Optional[str] = None
