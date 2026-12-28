import ipaddress
import platform
import socket
import struct

IP_UNICAST_IF  = 31

def bind_socket_to_interface(sock: socket.socket, adapter) -> None:
    """
    Configure an IPv4 socket to send traffic through a specific
    Windows network adapter.

    The adapter must provide:
    - is_up
    - ipv4
    - if_index
    - adapter_type
    """
    if platform.system() != 'Windows':
        raise NotImplementedError("Interface binding is only implemented for Windows.")

    if not adapter.is_up:
        raise ValueError("Cannot bind to a disconnected adapter.")

    if adapter.adapter_type not in {
        "WIFI", "ETHERNET", "USB_TETHERING"
    }:
        raise ValueError("Unsupported network adapter type.")

    if not adapter.ipv4:
        raise ValueError("Adapter has no IPv4 address.")

    if not adapter.if_index or not 1 <= adapter.if_index <= 0xFFFFFF:
        raise ValueError("Invalid adapter interface index.")

    try:
        ipaddress.IPv4Address(adapter.ipv4)
    except ipaddress.AddressValueError:
        raise ValueError("Invalid adapter IPv4 address.")


    # Windows expects the interface index in network byte order.
    interface_index = struct.pack("!I", adapter.if_index)

    # Select the outgoing network interface.
    sock.setsockopt(
        socket.IPPROTO_IP,
        IP_UNICAST_IF,
        interface_index,
    )

    # Bind the socket to this adapter's local IPv4 address.
    sock.bind((adapter.ipv4, 0))