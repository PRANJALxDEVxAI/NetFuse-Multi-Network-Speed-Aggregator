
from netfuse.downloader.checksum import save_sha256
from netfuse.downloader.retry_manager import download_chunk_with_retry
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
# from tempfile import TemporaryDirectory
from netfuse.downloader.resume_manager import (
    prepare_resume_directory,
    get_completed_chunks,
    cleanup_resume_directory,
)
from threading import Lock
from time import perf_counter
from typing import Callable, Optional

from netfuse.network.adapter_detector import get_usable_adapters
from netfuse.downloader.chunk_scheduler import (
    DownloadChunk,
    schedule_chunks,
    DEFAULT_CHUNK_SIZE,
)
from netfuse.downloader.probe import probe_range
# from netfuse.downloader.worker import download_chunk
from netfuse.downloader.writer import assemble_file


@dataclass
class MultiDownloadResult:
    output_path: str
    total_bytes: int
    chunk_count: int
    adapters_used: list[str]
    elapsed_seconds: float
    average_speed_mbps: float



def _download_adapter_chunks(
    url: str,
    chunks: list[DownloadChunk],
    total_size: int,
    adapter,
    temp_dir: str,
    timeout: int,
    progress_callback: Optional[Callable] = None,
    progress_lock: Optional[Lock] = None,
    progress_state: Optional[dict] = None,
):
    results = []

    for chunk in chunks:
        result = download_chunk_with_retry(
            url=url,
            chunk=chunk,
            total_size=total_size,
            adapter=adapter,
            temp_dir=temp_dir,
            timeout=timeout,
            max_retries=3,
        )
        chunk_path = Path(temp_dir) / f"chunk_{chunk.index}.part"
        save_sha256(chunk_path)

    

        results.append(result)

        if progress_callback:
            with progress_lock:
                progress_state["completed"] += result.bytes_written
                progress_callback(
                    progress_state["completed"],
                    total_size,
                )

    return results

def download_multi(
    url: str,
    output_path: str,
    adapters=None,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    timeout: int = 30,
    progress_callback: Optional[Callable] = None,
) -> MultiDownloadResult:

    started_at = perf_counter()

    if adapters is None:
        adapters = get_usable_adapters()

    adapters = [
        adapter for adapter in adapters
        if adapter.is_up
        and adapter.ipv4
        and adapter.if_index
        and adapter.adapter_type in {
            "WIFI", "ETHERNET", "USB_TETHERING"
        }
    ]

    if not adapters:
        raise RuntimeError("No usable network adapters found.")

    # Check Range support through an available adapter.
    probe_result = None
    probe_errors = []

    for adapter in adapters:
        try:
            probe_result = probe_range(
                url=url,
                adapter=adapter,
                timeout=timeout,
            )
            break
        except Exception as error:
            probe_errors.append(
                f"{adapter.name}: {error}"
            )

    if probe_result is None:
        raise ConnectionError(
            "Could not reach the download server through any adapter. "
            + " | ".join(probe_errors)
        )

    if not probe_result.supports_ranges:
        raise RuntimeError(
            "The server does not support HTTP Range downloads: "
            + str(probe_result.reason)
        )

    total_size = probe_result.file_size

    if total_size <= 0:
        raise ValueError("The server returned an invalid file size.")

    chunks = schedule_chunks(
        file_size=total_size,
        chunk_size=chunk_size,
    )

    # Assign chunks round-robin across adapters.
    # assignments = [[] for _ in adapters]


    # Prepare persistent resume storage.
    resume_dir = prepare_resume_directory(
        output_path=output_path,
        url=url,
        total_size=total_size,
        chunk_size=chunk_size,
    )

    # Find chunks already downloaded successfully.
    completed_chunks = get_completed_chunks(
        chunks=chunks,
        temp_dir=resume_dir,
    )

    completed_indexes = {
        chunk.index for chunk in completed_chunks
    }

    pending_chunks = [
        chunk for chunk in chunks
        if chunk.index not in completed_indexes
    ]

    completed_bytes = sum(
        chunk.size for chunk in completed_chunks
    )

    progress_lock = Lock()
    progress_state = {"completed": completed_bytes}

    if progress_callback:
        progress_callback(completed_bytes, total_size)

    # Distribute unfinished chunks across adapters.
    assignments = [[] for _ in adapters]

    for index, chunk in enumerate(pending_chunks):
        assignments[index % len(adapters)].append(chunk)

    active_assignments = [
        (adapters[index], assigned_chunks)
        for index, assigned_chunks in enumerate(assignments)
        if assigned_chunks
    ]

    started_at = perf_counter()

    if active_assignments:
        with ThreadPoolExecutor(
            max_workers=len(active_assignments)
        ) as executor:

            futures = []

            for adapter, assigned_chunks in active_assignments:
                future = executor.submit(
                    _download_adapter_chunks,
                    url,
                    assigned_chunks,
                    total_size,
                    adapter,
                    resume_dir,
                    timeout,
                    progress_callback,
                    progress_lock,
                    progress_state,
                )

                futures.append(future)

            for future in as_completed(futures):
                future.result()

    # Assemble all completed chunks.
    final_path = assemble_file(
        chunks=chunks,
        output_path=str(Path(output_path)),
        temp_dir=resume_dir,
        total_size=total_size,
    )

    elapsed = perf_counter() - started_at

    # Remove resume data only after successful assembly.
    cleanup_resume_directory(resume_dir)

    return MultiDownloadResult(
        output_path=final_path,
        total_bytes=total_size,
        chunk_count=len(chunks),
        adapters_used=[
            adapter.name
            for adapter, _ in active_assignments
        ],
        elapsed_seconds=elapsed,
        average_speed_mbps=(
            total_size / (1024 * 1024) / elapsed
            if elapsed > 0 else 0
        ),
    )
