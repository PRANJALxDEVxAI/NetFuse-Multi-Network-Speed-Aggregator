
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

    adapter_type: str = "UNKNOWN"
    interface_description: str = ""
    hardware_interface: Optional[bool] = None
    is_virtual: Optional[bool] = None
    if_index: Optional[int] = None
    media_type: str = ""
    physical_media_type: str = ""
    mac_address: str = ""
    status: str = ""
