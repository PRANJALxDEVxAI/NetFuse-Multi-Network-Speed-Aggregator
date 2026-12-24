
from netfuse.network.adapter_classifier import classify_adapter


test_adapters = [
    {
        "Name": "Wi-Fi",
        "InterfaceDescription": "Realtek RTL8852BE WiFi 6 802.11ax PCIe Adapter",
        "MediaType": "Native 802.11",
        "PhysicalMediaType": "Native 802.11",
        "Virtual": False,
        "HardwareInterface": True,
    },
    {
        "Name": "Ethernet",
        "InterfaceDescription": "Realtek PCIe GbE Family Controller",
        "MediaType": "802.3",
        "PhysicalMediaType": "802.3",
        "Virtual": False,
        "HardwareInterface": True,
    },
    {
        "Name": "WAN Miniport",
        "InterfaceDescription": "WAN Miniport (IPv6)",
        "MediaType": "802.3",
        "PhysicalMediaType": "Unspecified",
        "Virtual": True,
        "HardwareInterface": False,
    },
    {
        "Name": "USB Tethering",
        "InterfaceDescription": "Remote NDIS Compatible Device",
        "MediaType": "802.3",
        "PhysicalMediaType": "802.3",
        "Virtual": False,
        "HardwareInterface": True,
    },
]

for adapter in test_adapters:
    result = classify_adapter(adapter)
    print(f"{adapter['Name']}: {result}")
