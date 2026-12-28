"""Latency of each adapter, measured as TCP connect time."""

import time
from urllib.parse import urlsplit

from netfuse.network.http_connection import create_bound_socket


def measure_latency(url: str, adapter, timeout: float = 5.0):
    """Milliseconds to open a connection to the download server, or None."""
    parsed = urlsplit(url)
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    start = time.perf_counter()
    try:
        sock = create_bound_socket(parsed.hostname, port, adapter, timeout)
    except Exception:
        return None
    elapsed = (time.perf_counter() - start) * 1000
    sock.close()
    return elapsed
