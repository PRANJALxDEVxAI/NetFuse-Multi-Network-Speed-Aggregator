
from netfuse.network.adapter_classifier import classify_adapter


def test_wifi():
    metadata = {
        "Name": "Wi-Fi",
        "InterfaceDescription": "Realtek WiFi 6 802.11ax Adapter",
        "MediaType": "Native 802.11",
        "PhysicalMediaType": "Native 802.11",
        "Virtual": False,
        "HardwareInterface": True,
    }

    assert classify_adapter(metadata) == "WIFI"


def test_ethernet():
    metadata = {
        "Name": "Ethernet",
        "InterfaceDescription": "Realtek PCIe GbE Controller",
        "MediaType": "802.3",
        "PhysicalMediaType": "802.3",
        "Virtual": False,
        "HardwareInterface": True,
    }

    assert classify_adapter(metadata) == "ETHERNET"


def test_virtual_adapter():
    metadata = {
        "Name": "WAN Miniport",
        "InterfaceDescription": "WAN Miniport (IPv6)",
        "Virtual": True,
        "HardwareInterface": False,
    }

    assert classify_adapter(metadata) == "VIRTUAL"


def test_usb_tethering():
    metadata = {
        "Name": "USB Tethering",
        "InterfaceDescription": "Remote NDIS Compatible Device",
        "Virtual": False,
        "HardwareInterface": True,
    }

    assert classify_adapter(metadata) == "USB_TETHERING"


def test_unknown_adapter():
    assert classify_adapter({}) == "UNKNOWN"


def test_loopback():
    metadata = {
        "Name": "Loopback Pseudo-Interface 1",
        "InterfaceDescription": "Software Loopback Interface",
    }

    assert classify_adapter(metadata) == "LOOPBACK"
