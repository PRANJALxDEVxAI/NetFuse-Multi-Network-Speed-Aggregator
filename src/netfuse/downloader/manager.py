import time

from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

from netfuse.network.http_connection import open_url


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


def download_file(
    url: str,
    destination,
    adapter,
    progress_callback: Optional[Callable[[DownloadProgress], None]] = None,
    chunk_size: int = 64 * 1024,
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
        connection, response, _ = open_url(
            url,
            adapter=adapter,
            timeout=timeout,
            max_redirects=max_redirects,
            headers={"User-Agent": "NetFuse/0.1", "Accept-Encoding": "identity"},
        )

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
