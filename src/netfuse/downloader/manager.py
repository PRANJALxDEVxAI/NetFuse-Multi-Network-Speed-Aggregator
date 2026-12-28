
import socket
import ssl
import time

from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional
from urllib.parse import urljoin, urlsplit
from http.client import HTTPConnection, HTTPSConnection

from netfuse.network.interface_binding import bind_socket_to_interface


@dataclass
class DownloadProgress:
    downloaded_bytes: int
    total_bytes: Optional[int]
    speed_bps: float
    percent: Optional[float]


@dataclass
class DownloadResult:
    file_path: Path
    total_bytes: int
    elapsed_seconds: float
    average_speed_bps: float


def _create_bound_socket(host, port, adapter, timeout):
    """Create a TCP socket routed through the selected adapter."""

    addresses = socket.getaddrinfo(
    host,
    port,
    socket.AF_INET,
    socket.SOCK_STREAM,
    )

    last_error = None

    for family, sock_type, protocol, _, address in addresses:
        sock = socket.socket(family, sock_type, protocol)

        try:
            sock.settimeout(timeout)

            # Use the existing NetFuse interface-binding implementation.
            bind_socket_to_interface(sock, adapter)

            sock.connect(address)
            return sock

        except OSError as error:
            last_error = error
            sock.close()

        except Exception:
            sock.close()
            raise

    if last_error:
        raise last_error

    raise ConnectionError(f"Could not resolve or connect to {host}")


class BoundHTTPConnection(HTTPConnection):
    def __init__(self, host, port, adapter, timeout):
        super().__init__(host, port, timeout=timeout)
        self.adapter = adapter

    def connect(self):
        self.sock = _create_bound_socket(
            self.host,
            self.port,
            self.adapter,
            self.timeout,
        )


class BoundHTTPSConnection(HTTPSConnection):
    def __init__(self, host, port, adapter, timeout):
        super().__init__(host, port, timeout=timeout)
        self.adapter = adapter

    def connect(self):
        raw_socket = _create_bound_socket(
            self.host,
            self.port,
            self.adapter,
            self.timeout,
        )

        try:
            self.sock = self._context.wrap_socket(
                raw_socket,
                server_hostname=self.host,
            )
        except Exception:
            raw_socket.close()
            raise


def _open_response(url, adapter, timeout):
    """Open an HTTP response using the selected network adapter."""

    parsed = urlsplit(url)

    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError("A valid HTTP or HTTPS URL is required.")

    port = parsed.port or (443 if parsed.scheme == "https" else 80)

    if parsed.scheme == "https":
        connection = BoundHTTPSConnection(
            parsed.hostname, port, adapter, timeout
        )
    else:
        connection = BoundHTTPConnection(
            parsed.hostname, port, adapter, timeout
        )

    path = parsed.path or "/"

    if parsed.query:
        path += "?" + parsed.query

    try:
        connection.request(
            "GET",
            path,
            headers={
                "User-Agent": "NetFuse/0.1",
                "Accept-Encoding": "identity",
            },
        )

        return connection, connection.getresponse()

    except Exception:
        connection.close()
        raise


def download_file(
    url: str,
    destination,
    adapter,
    progress_callback: Optional[Callable[[DownloadProgress], None]] = None,
    chunk_size: int = 256 * 1024,
    timeout: float = 30.0,
    max_redirects: int = 5,
) -> DownloadResult:
    """
    Download a file through one selected network adapter.

    The destination is only replaced after a successful download.
    """

    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero.")

    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)

    temporary_path = destination.with_name(
        destination.name + ".netfuse.part"
    )

    start_time = time.monotonic()
    downloaded_bytes = 0

    if progress_callback:
        progress_callback(
            DownloadProgress(0, None, 0.0, None)
        )

    try:
        current_url = url

        # Follow HTTP redirects while retaining adapter binding.
        for redirect_count in range(max_redirects + 1):
            connection, response = _open_response(
                current_url, adapter, timeout
            )

            if response.status in {301, 302, 303, 307, 308}:
                location = response.getheader("Location")
                response.close()
                connection.close()

                if not location:
                    raise ConnectionError(
                        "Server returned a redirect without a Location header."
                    )

                if redirect_count == max_redirects:
                    raise ConnectionError("Maximum redirects exceeded.")

                current_url = urljoin(current_url, location)
                continue

            break

        try:
            if response.status != 200:
                raise ConnectionError(
                    f"Download failed: HTTP {response.status} "
                    f"{response.reason}"
                )

            content_length = response.getheader("Content-Length")

            try:
                total_bytes = (
                    int(content_length) if content_length is not None else None
                )
                if total_bytes is not None and total_bytes < 0:
                    total_bytes = None
            except ValueError:
                total_bytes = None

            with open(temporary_path, "wb") as file:
                while True:
                    chunk = response.read(chunk_size)

                    if not chunk:
                        break

                    file.write(chunk)
                    downloaded_bytes += len(chunk)

                    elapsed = max(
                        time.monotonic() - start_time, 0.000001
                    )

                    speed_bps = downloaded_bytes / elapsed

                    percent = (
                        downloaded_bytes / total_bytes * 100
                        if total_bytes
                        else None
                    )

                    if progress_callback:
                        progress_callback(
                            DownloadProgress(
                                downloaded_bytes,
                                total_bytes,
                                speed_bps,
                                percent,
                            )
                        )

            if total_bytes is not None and downloaded_bytes != total_bytes:
                raise ConnectionError(
                    f"Incomplete download: expected {total_bytes} bytes, "
                    f"received {downloaded_bytes} bytes."
                )

        finally:
            response.close()
            connection.close()

        temporary_path.replace(destination)

        elapsed = max(time.monotonic() - start_time, 0.000001)

        return DownloadResult(
            file_path=destination,
            total_bytes=downloaded_bytes,
            elapsed_seconds=elapsed,
            average_speed_bps=downloaded_bytes / elapsed,
        )

    except Exception:
        if temporary_path.exists():
            temporary_path.unlink()
        raise
