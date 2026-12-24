
from netfuse.network.adapter_detector import (
    get_network_adapters,
    get_usable_adapters,
)

print("\n========== ALL NETWORK ADAPTERS ==========\n")

for adapter in get_network_adapters():
    print(f"Name: {adapter.name}")
    print(f"Type: {adapter.adapter_type}")
    print(f"Description: {adapter.interface_description}")
    print(f"Status: {adapter.status}")
    print(f"Operational: {adapter.is_up}")
    print(f"IPv4: {adapter.ipv4}")
    print(f"Speed: {adapter.speed_mbps} Mbps")
    print(f"Interface Index: {adapter.if_index}")
    print("-" * 45)

print("\n========== USABLE ADAPTERS ==========\n")

for adapter in get_usable_adapters():
    print(f"{adapter.name} ({adapter.adapter_type}) - {adapter.ipv4}")
