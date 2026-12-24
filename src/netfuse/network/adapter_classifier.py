
def classify_adapter(metadata: dict) -> str:
    """
    Classify a Windows network adapter using Get-NetAdapter metadata.

    Possible results:
        WIFI
        ETHERNET
        USB_TETHERING
        VIRTUAL
        LOOPBACK
        UNKNOWN
    """

    name = str(metadata.get("Name") or "").lower()
    description = str(metadata.get("InterfaceDescription") or "").lower()

    media_type = str(metadata.get("MediaType") or "").lower()
    physical_media = str(metadata.get("PhysicalMediaType") or "").lower()

    is_virtual = metadata.get("Virtual") is True
    is_hardware = metadata.get("HardwareInterface") is True

    adapter_text = f"{name} {description}"

    # 1. Loopback adapters
    if "loopback" in adapter_text:
        return "LOOPBACK"

    # 2. USB tethering devices
    usb_keywords = (
        "remote ndis",
        "rndis",
        "usb ethernet",
        "usb network",
        "usb tether",
    )

    if any(keyword in adapter_text for keyword in usb_keywords):
        return "USB_TETHERING"

    # 3. Virtual adapters
    if is_virtual or not is_hardware:
        return "VIRTUAL"

    # 4. Physical Wi-Fi adapters
    if "802.11" in physical_media or "802.11" in media_type:
        return "WIFI"

    # 5. Physical Ethernet adapters
    if "802.3" in physical_media or "802.3" in media_type:
        return "ETHERNET"

    return "UNKNOWN"
