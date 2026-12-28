
import unittest
import socket
import struct
from types import SimpleNamespace
from unittest.mock import Mock, patch

from netfuse.network.interface_binding import (
    bind_socket_to_interface,
    IP_UNICAST_IF,
)


class TestInterfaceBinding(unittest.TestCase):

    def setUp(self):
        self.adapter = SimpleNamespace(
            name="Wi-Fi",
            is_up=True,
            ipv4="192.168.1.7",
            if_index=3,
            adapter_type="WIFI",
        )
        self.sock = Mock()

    @patch("netfuse.network.interface_binding.platform.system")
    def test_bind_wifi(self, mock_system):
        mock_system.return_value = "Windows"

        bind_socket_to_interface(self.sock, self.adapter)

        self.sock.setsockopt.assert_called_once_with(
            socket.IPPROTO_IP,
            IP_UNICAST_IF,
            struct.pack("!I", 3),
        )

        self.sock.bind.assert_called_once_with(
            ("192.168.1.7", 0)
        )

    @patch("netfuse.network.interface_binding.platform.system")
    def test_disconnected_adapter(self, mock_system):
        mock_system.return_value = "Windows"
        self.adapter.is_up = False

        with self.assertRaises(ValueError):
            bind_socket_to_interface(self.sock, self.adapter)

    @patch("netfuse.network.interface_binding.platform.system")
    def test_invalid_interface_index(self, mock_system):
        mock_system.return_value = "Windows"
        self.adapter.if_index = 0

        with self.assertRaises(ValueError):
            bind_socket_to_interface(self.sock, self.adapter)

    @patch("netfuse.network.interface_binding.platform.system")
    def test_unsupported_adapter(self, mock_system):
        mock_system.return_value = "Windows"
        self.adapter.adapter_type = "VIRTUAL"

        with self.assertRaises(ValueError):
            bind_socket_to_interface(self.sock, self.adapter)


if __name__ == "__main__":
    unittest.main()
