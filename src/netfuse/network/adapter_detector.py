
import socket
import psutil

from netfuse.network.adapter_info import AdapterInfo


def get_network_adapters() -> list[AdapterInfo]:
    adapters = []

    interfaces = psutil.net_if_addrs()
    interface_stats = psutil.net_if_stats()

    for name, addresses in interfaces.items():

        stats = interface_stats.get(name)

        adapter = AdapterInfo(
            name=name,
            is_up=stats.isup if stats else False,
            speed_mbps=stats.speed if stats else 0,
            mtu=stats.mtu if stats else 0,
        )

        for address in addresses:

            if address.family == socket.AF_INET:
                adapter.ipv4 = address.address

            elif address.family == socket.AF_INET6:
                adapter.ipv6 = address.address

        adapters.append(adapter)

    return adapters



def get_usable_adapters() -> list[AdapterInfo]:
    adapters = get_network_adapters()
    usable_adapters = []

    for adapter in adapters:

        # Ignore disconnected adapters
        if not adapter.is_up:
            continue

        # Ignore loopback
        if adapter.ipv4 == "127.0.0.1":
            continue

        # Ignore missing IPv4 addresses
        if adapter.ipv4 is None:
            continue

        # Ignore automatically assigned link-local IPv4 addresses
        if adapter.ipv4.startswith("169.254."):
            continue

        usable_adapters.append(adapter)

    return usable_adapters
