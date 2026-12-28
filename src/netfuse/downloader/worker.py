import os
import re
import time
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

from netfuse.network.http_connection import (
    BoundHTTPConnection,
    BoundHTTPSConnection,
)
from netfuse.downloader.chunk_scheduler import DownloadChunk


@dataclass
class ChunkDownloadResult:
    chunk_index: int
    file_path: str
    bytes_written: int
    elapsed_seconds: float
    speed_mbps: float


class DownloadCancelled(Exception):
    """Raised when the user pauses or cancels a download."""


def download_chunk(
    url: str,
    chunk: DownloadChunk,
    total_size: int,
    adapter,
    temp_dir: str,
    timeout: int = 30,
    on_bytes=None,
    cancel_event=None,
) -> ChunkDownloadResult:
    """
    Download one exact byte range through a selected network adapter.
    Save it as an individual temporary chunk file.
    """

    parsed = urlsplit(url)

    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError("A valid HTTP or HTTPS URL is required.")

    if total_size <= 0:
        raise ValueError("Total file size must be positive.")

    if chunk.start < 0 or chunk.end < chunk.start:
        raise ValueError("Invalid chunk byte range.")

    if chunk.end >= total_size:
        raise ValueError("Chunk exceeds the total file size.")

    expected_size = chunk.size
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

    os.makedirs(temp_dir, exist_ok=True)

    final_path = Path(temp_dir) / f"chunk_{chunk.index}.part"
    temporary_path = Path(temp_dir) / f"chunk_{chunk.index}.part.tmp"

    start_time = time.perf_counter()
    bytes_written = 0

    try:
        connection.request(
            "GET",
            path,
            headers={
                "Range": f"bytes={chunk.start}-{chunk.end}",
                "Accept-Encoding": "identity",
                "User-Agent": "NetFuse/1.0",
            },
        )

        response = connection.getresponse()

        if response.status != 206:
            raise RuntimeError(
                f"Chunk {chunk.index}: expected HTTP 206, "
                f"received HTTP {response.status}."
            )

        content_range = response.getheader("Content-Range", "").strip()

        match = re.fullmatch(
            r"bytes (\d+)-(\d+)/(\d+)",
            content_range,
        )

        if not match:
            raise RuntimeError(
                f"Chunk {chunk.index}: invalid Content-Range header: "
                f"{content_range!r}"
            )

        actual_start, actual_end, actual_total = map(int, match.groups())

        if (
            actual_start != chunk.start
            or actual_end != chunk.end
            or actual_total != total_size
        ):
            raise RuntimeError(
                f"Chunk {chunk.index}: server returned an unexpected range: "
                f"{content_range}"
            )

        content_length = response.getheader("Content-Length")

        if content_length is not None and int(content_length) != expected_size:
            raise RuntimeError(
                f"Chunk {chunk.index}: unexpected Content-Length."
            )

        with open(temporary_path, "wb") as output:
            while bytes_written < expected_size:
                if cancel_event is not None and cancel_event.is_set():
                    raise DownloadCancelled()

                remaining = expected_size - bytes_written
                data = response.read(min(64 * 1024, remaining))

                if not data:
                    raise RuntimeError(
                        f"Chunk {chunk.index}: connection ended early."
                    )

                output.write(data)
                bytes_written += len(data)
                if on_bytes:
                    on_bytes(len(data))

        if bytes_written != expected_size:
            raise RuntimeError(
                f"Chunk {chunk.index}: expected {expected_size} bytes, "
                f"received {bytes_written}."
            )

        os.replace(temporary_path, final_path)

        elapsed = time.perf_counter() - start_time
        elapsed = max(elapsed, 0.000001)

        speed_mbps = (bytes_written / (1024 * 1024)) / elapsed

        return ChunkDownloadResult(
            chunk_index=chunk.index,
            file_path=str(final_path),
            bytes_written=bytes_written,
            elapsed_seconds=elapsed,
            speed_mbps=speed_mbps,
        )

    except Exception:
        # These bytes are thrown away, so take them back off the counters.
        if on_bytes and bytes_written:
            on_bytes(-bytes_written)

        if temporary_path.exists():
            temporary_path.unlink()

        raise

    finally:
        connection.close()