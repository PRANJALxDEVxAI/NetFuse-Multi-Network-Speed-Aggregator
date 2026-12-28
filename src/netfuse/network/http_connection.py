"""HTTP(S) connections that leave through a chosen network adapter."""

import socket
from http.client import HTTPConnection, HTTPSConnection
from urllib.parse import urljoin, urlsplit

from netfuse.network.interface_binding import bind_socket_to_interface

REDIRECT_CODES = {301, 302, 303, 307, 308}


def create_bound_socket(host, port, adapter, timeout):
    """Connect a TCP socket, trying every IPv4 address of the host."""
    last_error = None

    for family, kind, protocol, _, address in socket.getaddrinfo(
        host, port, socket.AF_INET, socket.SOCK_STREAM
    ):
        sock = socket.socket(family, kind, protocol)
        try:
            sock.settimeout(timeout)
            if adapter is not None:
                bind_socket_to_interface(sock, adapter)
            sock.connect(address)
            return sock
        except OSError as error:
            last_error = error
            sock.close()
        except Exception:
            sock.close()
            raise

    raise last_error or ConnectionError(f"Could not connect to {host}")


class BoundHTTPConnection(HTTPConnection):
    def __init__(self, host, port, adapter=None, timeout=15):
        super().__init__(host, port, timeout=timeout)
        self.adapter = adapter

    def connect(self):
        self.sock = create_bound_socket(self.host, self.port, self.adapter, self.timeout)


class BoundHTTPSConnection(HTTPSConnection):
    def __init__(self, host, port, adapter=None, timeout=15):
        super().__init__(host, port, timeout=timeout)
        self.adapter = adapter

    def connect(self):
        raw = create_bound_socket(self.host, self.port, self.adapter, self.timeout)
        try:
            self.sock = self._context.wrap_socket(raw, server_hostname=self.host)
        except Exception:
            raw.close()
            raise


def open_url(url, adapter=None, headers=None, timeout=15, max_redirects=5):
    """
    GET a URL through an adapter, following redirects.

    Returns (connection, response, final_url). The caller closes both.
    """
    for _ in range(max_redirects + 1):
        parsed = urlsplit(url)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            raise ValueError("A valid HTTP or HTTPS URL is required.")

        cls = BoundHTTPSConnection if parsed.scheme == "https" else BoundHTTPConnection
        connection = cls(parsed.hostname, parsed.port, adapter=adapter, timeout=timeout)
        path = parsed.path or "/"
        if parsed.query:
            path += "?" + parsed.query

        try:
            connection.request("GET", path, headers=headers or {})
            response = connection.getresponse()
        except Exception:
            connection.close()
            raise

        if response.status not in REDIRECT_CODES:
            return connection, response, url

        location = response.getheader("Location")
        response.close()
        connection.close()
        if not location:
            raise ConnectionError("Redirect without a Location header.")
        url = urljoin(url, location)

    raise ConnectionError("Maximum redirects exceeded.")
