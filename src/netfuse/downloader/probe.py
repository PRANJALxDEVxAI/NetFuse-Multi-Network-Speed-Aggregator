import re
from dataclasses import dataclass

from netfuse.network.http_connection import open_url


@dataclass
class RangeProbeResult:
    supports_ranges: bool
    file_size: int | None
    status_code: int
    content_type: str
    reason: str
    final_url: str = ""
    filename: str = ""


def probe_range(url: str, adapter=None, timeout: int = 15) -> RangeProbeResult:
    """
    Check whether a server supports HTTP byte-range requests.

    Requests only the first byte of the remote file and follows redirects.
    """
    connection, response, final_url = open_url(
        url,
        adapter=adapter,
        timeout=timeout,
        headers={
            "Range": "bytes=0-0",
            "Accept-Encoding": "identity",
            "User-Agent": "NetFuse/1.0",
        },
    )

    try:
        status = response.status
        content_type = response.getheader("Content-Type", "")
        content_range = response.getheader("Content-Range", "")
        filename = response.headers.get_filename() or ""

        def result(ok, size, reason):
            return RangeProbeResult(
                ok, size, status, content_type, reason, final_url, filename
            )

        if status != 206:
            return result(False, None, "Server did not return HTTP 206 Partial Content.")

        match = re.fullmatch(r"bytes 0-0/(\d+)", content_range.strip())
        if not match:
            return result(False, None, "Missing or invalid Content-Range header.")

        # Read at most two bytes to validate the one-byte response.
        if len(response.read(2)) != 1:
            return result(False, None, "Server did not return exactly one byte.")

        return result(True, int(match.group(1)), "HTTP byte-range requests are supported.")
    finally:
        response.close()
        connection.close()
