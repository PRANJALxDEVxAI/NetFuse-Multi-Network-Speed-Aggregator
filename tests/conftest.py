import os
import threading
from types import SimpleNamespace

import pytest

from netfuse.network import http_connection
from tools.test_server.range_server import make_server


def fake_adapter(name, ip):
    return SimpleNamespace(
        name=name, is_up=True, ipv4=ip, if_index=1, adapter_type="ETHERNET"
    )


@pytest.fixture
def adapters(monkeypatch):
    """Two loopback "adapters". The real binding needs Windows and real hardware."""
    monkeypatch.setattr(
        http_connection,
        "bind_socket_to_interface",
        lambda sock, adapter: sock.bind((adapter.ipv4, 0)),
    )
    return [fake_adapter("A", "127.0.0.1"), fake_adapter("B", "127.0.0.2")]


@pytest.fixture
def serve():
    servers = []

    def start(size=4 * 1024 * 1024, rate_kbps=0):
        data = os.urandom(size)
        server = make_server(data, rate_kbps=rate_kbps)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        servers.append(server)
        return f"http://127.0.0.1:{server.server_address[1]}", data, server

    yield start
    for server in servers:
        server.shutdown()
        server.server_close()


@pytest.fixture(autouse=True)
def private_app_data(tmp_path, monkeypatch):
    monkeypatch.setenv("NETFUSE_HOME", str(tmp_path / "appdata"))
