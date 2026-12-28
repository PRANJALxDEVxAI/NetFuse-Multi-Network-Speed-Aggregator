
import json
import socket
import subprocess
import ipaddress
import platform

import psutil

from netfuse.network.adapter_info import AdapterInfo
from netfuse.network.adapter_classifier import classify_adapter


def get_windows_adapter_metadata() -> dict:
    """
    Fetch adapter metadata from Windows PowerShell.

    Returns a dictionary indexed by lowercase adapter name.
    """

    if platform.system() != "Windows":
        return {}

    command = (
        "Get-NetAdapter -IncludeHidden | "
        "Select-Object Name, InterfaceDescription, Status, "
        "MediaType, PhysicalMediaType, Virtual, "
        "HardwareInterface, MacAddress, ifIndex | "
        "ConvertTo-Json -Compress"
    )

    try:
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-Command", command],
            capture_output=True,
            text=True,
            check=True,
            timeout=15,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )

        output = result.stdout.strip()

        if not output:
            return {}

        data = json.loads(output)

        # PowerShell returns an object instead of a list
        # when only one adapter is found.
        if isinstance(data, dict):
            data = [data]

        return {
            str(item.get("Name", "")).lower(): item
            for item in data
            if item.get("Name")
        }

    except (
        FileNotFoundError,
        subprocess.SubprocessError,
        json.JSONDecodeError,
    ):
        return {}


def get_network_adapters() -> list[AdapterInfo]:
    adapters = []

    interfaces = psutil.net_if_addrs()
    interface_stats = psutil.net_if_stats()
    windows_metadata = get_windows_adapter_metadata()

    for name, addresses in interfaces.items():

        stats = interface_stats.get(name)

        # Match the psutil interface to Windows metadata.
        metadata = windows_metadata.get(name.lower(), {})

        adapter = AdapterInfo(
            name=name,
            is_up=stats.isup if stats else False,
            speed_mbps=stats.speed if stats else 0,
            mtu=stats.mtu if stats else 0,

            adapter_type=classify_adapter(metadata),
            interface_description=metadata.get(
                "InterfaceDescription", ""
            ),
            hardware_interface=metadata.get("HardwareInterface"),
            is_virtual=metadata.get("Virtual"),
            if_index=metadata.get("ifIndex"),
            media_type=str(metadata.get("MediaType") or ""),
            physical_media_type=str(
                metadata.get("PhysicalMediaType") or ""
            ),
            mac_address=metadata.get("MacAddress", ""),
            status=metadata.get("Status", ""),
        )

        for address in addresses:

            if address.family == socket.AF_INET:
                adapter.ipv4 = address.address

            elif address.family == socket.AF_INET6:
                adapter.ipv6 = address.address

        # Detect loopback from the actual IP as well.
        if adapter.ipv4:
            try:
                if ipaddress.ip_address(adapter.ipv4).is_loopback:
                    adapter.adapter_type = "LOOPBACK"
            except ValueError:
                pass

        adapters.append(adapter)

    return adapters


def get_usable_adapters() -> list[AdapterInfo]:
    adapters = get_network_adapters()
    usable_adapters = []
    allowed_types = {
        "WIFI",
        "ETHERNET",
        "USB_TETHERING",
    }

    for adapter in adapters:

        # Ignore disconnected adapters.
        if not adapter.is_up:
            continue

        # Ignore missing IPv4 addresses.
        if not adapter.ipv4:
            continue

        if adapter.adapter_type not in allowed_types:
            continue

        try:
            ip = ipaddress.ip_address(adapter.ipv4)
        except ValueError:
            continue

        # Ignore loopback and automatically assigned addresses.
        if ip.is_loopback or ip.is_link_local:
            continue

        usable_adapters.append(adapter)

    return usable_adapters
