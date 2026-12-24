
def classify_adapter(metadata: dict) -> str:
    """
    Classify a Windows network adapter.

    Possible results:
        WIFI, ETHERNET, USB_TETHERING,
        VIRTUAL, LOOPBACK, UNKNOWN
    """

    name = str(metadata.get("Name") or "").lower()
    description = str(
        metadata.get("InterfaceDescription") or ""
    ).lower()

    media_type = str(
        metadata.get("MediaType") or ""
    ).lower()

    physical_media = str(
        metadata.get("PhysicalMediaType") or ""
    ).lower()

    adapter_text = f"{name} {description}"

    # 1. Loopback
    if "loopback" in adapter_text:
        return "LOOPBACK"

    # 2. USB tethering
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
    if (
        metadata.get("Virtual") is True
        or metadata.get("HardwareInterface") is False
    ):
        return "VIRTUAL"

    # 4. Wi-Fi
    if "802.11" in physical_media or "802.11" in media_type:
        return "WIFI"

    # 5. Ethernet
    if "802.3" in physical_media or "802.3" in media_type:
        return "ETHERNET"

    return "UNKNOWN"
