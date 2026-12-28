import http.client
import re
import socket
import ssl
from dataclasses import dataclass
from urllib.parse import urlsplit

from netfuse.network.interface_binding import bind_socket_to_interface


@dataclass
class RangeProbeResult:
    supports_ranges: bool
    file_size: int | None
    status_code: int
    content_type: str
    reason: str


class BoundHTTPConnection(http.client.HTTPConnection):
    """HTTP connection that uses a selected network adapter."""

    def __init__(self, host, port, adapter=None, timeout=15):
        super().__init__(host, port, timeout=timeout)
        self.adapter = adapter

    def connect(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(self.timeout)

        try:
            if self.adapter is not None:
                bind_socket_to_interface(sock, self.adapter)

            sock.connect((self.host, self.port))
            self.sock = sock
        except Exception:
            sock.close()
            raise


class BoundHTTPSConnection(http.client.HTTPSConnection):
    """HTTPS connection that uses a selected network adapter."""

    def __init__(self, host, port, adapter=None, timeout=15):
        super().__init__(host, port, timeout=timeout)
        self.adapter = adapter

    def connect(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(self.timeout)

        try:
            if self.adapter is not None:
                bind_socket_to_interface(sock, self.adapter)

            sock.connect((self.host, self.port))

            context = self._context or ssl.create_default_context()
            self.sock = context.wrap_socket(
                sock,
                server_hostname=self.host,
            )
        except Exception:
            sock.close()
            raise


def probe_range(url: str, adapter=None, timeout: int = 15) -> RangeProbeResult:
    """
    Check whether a server supports HTTP byte-range requests.

    Requests only the first byte of the remote file.
    """

    parsed = urlsplit(url)

    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError("A valid HTTP or HTTPS URL is required.")

    host = parsed.hostname
    port = parsed.port
    path = parsed.path or "/"

    if parsed.query:
        path += f"?{parsed.query}"

    connection_class = (
        BoundHTTPSConnection
        if parsed.scheme == "https"
        else BoundHTTPConnection
    )

    connection = connection_class(
        host,
        port,
        adapter=adapter,
        timeout=timeout,
    )

    try:
        connection.request(
            "GET",
            path,
            headers={
                "Range": "bytes=0-0",
                "Accept-Encoding": "identity",
                "User-Agent": "NetFuse/1.0",
            },
        )

        response = connection.getresponse()
        status = response.status
        content_type = response.getheader("Content-Type", "")
        content_range = response.getheader("Content-Range", "")

        # Read at most two bytes to validate the one-byte response.
        body = response.read(2)

        if status != 206:
            return RangeProbeResult(
                False,
                None,
                status,
                content_type,
                "Server did not return HTTP 206 Partial Content.",
            )

        match = re.fullmatch(r"bytes 0-0/(\d+)", content_range.strip())

        if not match:
            return RangeProbeResult(
                False,
                None,
                status,
                content_type,
                "Missing or invalid Content-Range header.",
            )

        if len(body) != 1:
            return RangeProbeResult(
                False,
                None,
                status,
                content_type,
                "Server did not return exactly one byte.",
            )

        file_size = int(match.group(1))

        return RangeProbeResult(
            True,
            file_size,
            status,
            content_type,
            "HTTP byte-range requests are supported.",
        )

    finally:
        connection.close()