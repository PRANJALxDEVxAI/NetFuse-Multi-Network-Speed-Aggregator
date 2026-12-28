
from netfuse.downloader.checksum import save_sha256
from netfuse.downloader.retry_manager import download_chunk_with_retry
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
from netfuse.downloader.resume_manager import (
    prepare_resume_directory,
    get_completed_chunks,
    cleanup_resume_directory,
)
from threading import Event, Lock
from time import perf_counter
from typing import Callable, Optional

from netfuse.network.adapter_detector import get_usable_adapters
from netfuse.downloader.chunk_scheduler import (
    DownloadChunk,
    schedule_chunks,
    DEFAULT_CHUNK_SIZE,
)
from netfuse.downloader.probe import probe_range
from netfuse.downloader.worker import DownloadCancelled
from netfuse.downloader.writer import assemble_file


@dataclass
class MultiDownloadResult:
    output_path: str
    total_bytes: int
    chunk_count: int
    adapters_used: list[str]
    elapsed_seconds: float
    average_speed_mbps: float



class _ChunkQueue:
    """
    Shared work queue. Fast adapters naturally take more chunks, and a chunk
    from a failed adapter goes back for the others to pick up.
    """

    def __init__(self, chunks):
        self.pending = deque(chunks)
        self.in_flight = 0
        self.lock = Lock()
        self.dead = {}  # adapter name -> the error that stopped it

    def take(self):
        with self.lock:
            if not self.pending:
                return None
            self.in_flight += 1
            return self.pending.popleft()

    def done(self):
        with self.lock:
            self.in_flight -= 1

    def fail(self, chunk, adapter_name, error):
        with self.lock:
            self.in_flight -= 1
            self.pending.appendleft(chunk)
            self.dead.setdefault(adapter_name, error)

    def finished(self):
        with self.lock:
            return not self.pending and self.in_flight == 0


def _adapter_worker(queue, adapter, slot, job):
    """One connection on one adapter. slot > 0 only works in turbo mode."""
    cancel = job["cancel_event"]

    while not queue.finished() and adapter.name not in queue.dead:
        if cancel is not None and cancel.is_set():
            return

        enabled = job["is_enabled"] is None or job["is_enabled"](adapter.name)
        allowed = slot == 0 or (job["turbo"] is not None and job["turbo"].is_set())
        chunk = queue.take() if enabled and allowed else None

        if chunk is None:
            time.sleep(0.05)
            continue

        hooks = {}
        if job["on_chunk"]:
            job["on_chunk"](chunk.index, adapter.name, "active")
        if job["on_bytes"]:
            hooks["on_bytes"] = lambda n, name=adapter.name: job["on_bytes"](name, n)
        if cancel is not None:
            hooks["cancel_event"] = cancel

        try:
            result = download_chunk_with_retry(
                url=job["url"],
                chunk=chunk,
                total_size=job["total_size"],
                adapter=adapter,
                temp_dir=job["temp_dir"],
                timeout=job["timeout"],
                max_retries=3,
                **hooks,
            )
            save_sha256(Path(job["temp_dir"]) / f"chunk_{chunk.index}.part")
        except Exception as error:
            queue.fail(chunk, adapter.name, error)
            if job["on_chunk"]:
                job["on_chunk"](chunk.index, adapter.name, "pending")
            return

        queue.done()
        job["used"].add(adapter.name)
        if job["on_chunk"]:
            job["on_chunk"](chunk.index, adapter.name, "done")

        if job["progress_callback"]:
            with job["progress_lock"]:
                job["completed"] += result.bytes_written
                job["progress_callback"](job["completed"], job["total_size"])


def download_multi(
    url: str,
    output_path: str,
    adapters=None,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    timeout: int = 30,
    progress_callback: Optional[Callable] = None,
    on_bytes: Optional[Callable] = None,
    on_chunk: Optional[Callable] = None,
    is_enabled: Optional[Callable] = None,
    cancel_event: Optional[Event] = None,
    turbo_event: Optional[Event] = None,
    turbo_connections: int = 4,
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

    if progress_callback:
        progress_callback(completed_bytes, total_size)

    if on_chunk:
        for chunk in completed_chunks:
            on_chunk(chunk.index, None, "done")

    queue = _ChunkQueue(pending_chunks)
    job = {
        # Use the address the probe was redirected to, if any.
        "url": getattr(probe_result, "final_url", "") or url,
        "total_size": total_size,
        "temp_dir": resume_dir,
        "timeout": timeout,
        "progress_callback": progress_callback,
        "progress_lock": Lock(),
        "completed": completed_bytes,
        "on_bytes": on_bytes,
        "on_chunk": on_chunk,
        "is_enabled": is_enabled,
        "cancel_event": cancel_event,
        "turbo": turbo_event,
        "used": set(),
    }
    slots = turbo_connections if turbo_event is not None else 1

    started_at = perf_counter()

    if pending_chunks:
        with ThreadPoolExecutor(max_workers=len(adapters) * slots) as executor:
            futures = [
                executor.submit(_adapter_worker, queue, adapter, slot, job)
                for adapter in adapters
                for slot in range(slots)
            ]

            for future in as_completed(futures):
                future.result()

    if cancel_event is not None and cancel_event.is_set():
        raise DownloadCancelled()

    if queue.pending:
        details = " | ".join(f"{name}: {error}" for name, error in queue.dead.items())
        raise ConnectionError(f"Every adapter failed. {details}")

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
        adapters_used=sorted(job["used"]),
        elapsed_seconds=elapsed,
        average_speed_mbps=(
            total_size / (1024 * 1024) / elapsed
            if elapsed > 0 else 0
        ),
    )
