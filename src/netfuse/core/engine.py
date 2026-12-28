"""
The layer between the dashboard and the downloader. No Qt code in here.

Downloads run on background threads; the UI polls snapshot().
"""

import shutil
import threading
import time
from pathlib import Path

from netfuse.core.state import AppConfig, Status
from netfuse.downloader.checksum import verify_sha256
from netfuse.downloader.chunk_scheduler import DEFAULT_CHUNK_SIZE
from netfuse.downloader.manager import download_file
from netfuse.downloader.multi_manager import download_multi
from netfuse.downloader.probe import probe_range
from netfuse.downloader.worker import DownloadCancelled
from netfuse.monitoring.bandwidth import SpeedMeter
from netfuse.monitoring.statistics import chunk_cells, eta_seconds
from netfuse.network.adapter_detector import get_usable_adapters
from netfuse.network.connection_monitor import measure_latency
from netfuse.storage.download_history import add_download
from netfuse.storage.metadata import output_path_for, safe_filename
from netfuse.utils.logger import get_logger


def choose_chunk_size(total: int) -> int:
    """About 64 chunks, between 512 KiB and 8 MiB. Must stay deterministic for resume."""
    return min(DEFAULT_CHUNK_SIZE, max(512 * 1024, total // 64))


class DownloadEngine:
    def __init__(self, config: AppConfig | None = None, adapter_source=get_usable_adapters):
        self.config = config or AppConfig.load()
        self.log = get_logger()
        self._adapter_source = adapter_source
        self._lock = threading.RLock()
        self._thread = None
        self._cancel = threading.Event()
        self.turbo = threading.Event()

        self.adapters = []
        self.disabled = set()
        self.scanning = False
        self.status = Status.IDLE
        self.message = "Paste a download link and press Start."
        self.url = ""
        self.folder = ""
        self.expected_sha = ""
        self.output_path = None
        self.total = 0
        self.downloaded = 0
        self.resumable = True
        self.chunks = []
        self.chunks_done = 0
        self._meters = {}
        self._latency = {}

    # ---- adapters -------------------------------------------------------

    def refresh_adapters(self) -> None:
        """Detection calls PowerShell and can take seconds, so run it aside."""
        if self.scanning:
            return
        self.scanning = True
        threading.Thread(target=self._scan, daemon=True).start()

    def _scan(self) -> None:
        try:
            found = self._adapter_source()
        except Exception as error:
            self.log.exception("Adapter detection failed")
            found = []
            self.message = f"Adapter detection failed: {error}"
        with self._lock:
            self.adapters = found
        self.scanning = False

    def set_enabled(self, name: str, enabled: bool) -> None:
        (self.disabled.discard if enabled else self.disabled.add)(name)

    def set_turbo(self, on: bool) -> None:
        (self.turbo.set if on else self.turbo.clear)()

    # ---- controls -------------------------------------------------------

    def start(self, url: str, folder: str, expected_sha: str = "") -> None:
        url = url.strip()
        if self.status.busy:
            return
        if not url.lower().startswith(("http://", "https://")):
            self.status, self.message = Status.ERROR, "Enter a link starting with http:// or https://"
            return
        # Same link and folder as a paused or failed run: keep the same file.
        if url != self.url or folder != self.folder or self.status == Status.COMPLETED:
            self.output_path = None
        self.url, self.folder = url, folder
        self.expected_sha = expected_sha.strip()
        self._launch()

    def resume(self) -> None:
        if self.status in (Status.PAUSED, Status.ERROR) and self.url:
            self._launch()

    def pause(self) -> None:
        if self.status in (Status.STARTING, Status.DOWNLOADING):
            self.status, self.message = Status.PAUSING, "Pausing..."
            self._cancel.set()

    def cancel(self) -> None:
        """Stop and delete the partial data, without freezing the UI."""
        if self.status in (Status.IDLE, Status.COMPLETED):
            return
        self.status, self.message = Status.PAUSING, "Cancelling..."
        self._cancel.set()
        threading.Thread(target=self._discard, args=(self._thread,), daemon=True).start()

    def _discard(self, worker) -> None:
        if worker:
            worker.join()
        if self.output_path:
            shutil.rmtree(str(self.output_path) + ".netfuse_temp", ignore_errors=True)
        with self._lock:
            self.output_path, self.url = None, ""
            self.total = self.downloaded = self.chunks_done = 0
            self.chunks = []
            self.status, self.message = Status.IDLE, "Download cancelled."

    def shutdown(self) -> None:
        self._cancel.set()
        self.wait()

    def wait(self, timeout=None) -> None:
        if self._thread:
            self._thread.join(timeout)

    # ---- worker ---------------------------------------------------------

    def _launch(self) -> None:
        self._cancel = threading.Event()
        self.status, self.message = Status.STARTING, "Checking the server..."
        self.total = self.downloaded = self.chunks_done = 0
        self.chunks = []
        self._meters = {}
        self._thread = threading.Thread(target=self._run, args=(self._cancel,), daemon=True)
        self._thread.start()

    def _run(self, cancel) -> None:
        try:
            self._download(cancel)
        except DownloadCancelled:
            self.status = Status.PAUSED
            self.message = (
                "Paused. Finished chunks are kept."
                if self.resumable
                else "Paused. This server cannot resume, so it will restart from zero."
            )
        except Exception as error:
            self.log.exception("Download failed: %s", self.url)
            self.status, self.message = Status.ERROR, str(error)

    def _download(self, cancel) -> None:
        adapters = self._adapter_source()
        with self._lock:
            self.adapters = adapters
        chosen = [a for a in adapters if a.name not in self.disabled]
        if not chosen:
            raise RuntimeError(
                "No usable network adapter. Connect Wi-Fi, Ethernet or USB tethering "
                "and switch it on (Windows only)."
            )

        probe, errors, good = None, [], None
        for adapter in chosen:
            try:
                probe = probe_range(self.url, adapter, timeout=self.config.timeout_seconds)
                good = adapter
                break
            except Exception as error:
                errors.append(f"{adapter.name}: {error}")
        if probe is None:
            raise ConnectionError("Could not reach the server. " + " | ".join(errors))
        if cancel.is_set():
            raise DownloadCancelled()

        if self.output_path is None:
            name = safe_filename(probe.final_url or self.url, probe.filename)
            self.output_path = output_path_for(self.folder, name, self.url)

        threading.Thread(target=self._measure_latency, args=(chosen,), daemon=True).start()
        self.resumable = probe.supports_ranges
        started = time.monotonic()

        if probe.supports_ranges:
            used = self._download_split(adapters, probe.file_size, cancel)
        else:
            used = self._download_single(good, cancel)

        seconds = time.monotonic() - started
        if self.expected_sha and not verify_sha256(self.output_path, self.expected_sha):
            raise ValueError(f"SHA-256 does not match! Do not trust {self.output_path}")

        try:
            add_download(self.url, self.output_path, self.total, seconds, used)
        except Exception:
            self.log.exception("Could not save history")

        self.status = Status.COMPLETED
        checked = " SHA-256 verified." if self.expected_sha else ""
        self.message = f"Saved to {self.output_path}.{checked}"

    def _download_split(self, adapters, total, cancel) -> list:
        size = choose_chunk_size(total)
        with self._lock:
            self.total = total
            self.chunks = [("pending", None)] * ((total + size - 1) // size)
        self.status, self.message = Status.DOWNLOADING, "Downloading..."
        first = [True]

        def on_progress(done, _total):
            # Only the first call matters: bytes already on disk from last time.
            if first[0]:
                first[0] = False
                with self._lock:
                    self.downloaded = done

        def on_chunk(index, adapter_name, state):
            with self._lock:
                if state == "done":
                    self.chunks_done += 1
                self.chunks[index] = (state, adapter_name)

        result = download_multi(
            url=self.url,
            output_path=str(self.output_path),
            adapters=adapters,
            chunk_size=size,
            timeout=self.config.timeout_seconds,
            progress_callback=on_progress,
            on_bytes=self._add_bytes,
            on_chunk=on_chunk,
            is_enabled=lambda name: name not in self.disabled,
            cancel_event=cancel,
            turbo_event=self.turbo,
            turbo_connections=self.config.turbo_connections,
        )
        return result.adapters_used

    def _download_single(self, adapter, cancel) -> list:
        self.status = Status.DOWNLOADING
        self.message = "Server does not allow splitting: using one adapter."
        seen = [0]

        def on_progress(progress):
            if cancel.is_set():
                raise DownloadCancelled()
            self.total = progress.total_bytes or 0
            self._add_bytes(adapter.name, progress.downloaded_bytes - seen[0])
            seen[0] = progress.downloaded_bytes

        result = download_file(
            self.url,
            self.output_path,
            adapter,
            progress_callback=on_progress,
            timeout=self.config.timeout_seconds,
        )
        self.total = result.total_bytes
        return [adapter.name]

    def _add_bytes(self, name: str, count: int) -> None:
        with self._lock:
            self.downloaded += count
            self._meters.setdefault(name, SpeedMeter()).add(count)

    def _measure_latency(self, adapters) -> None:
        for adapter in adapters:
            self._latency[adapter.name] = measure_latency(self.url, adapter)

    # ---- read by the UI -------------------------------------------------

    def snapshot(self) -> dict:
        with self._lock:
            live = self.status == Status.DOWNLOADING
            adapters = [
                {
                    "name": a.name,
                    "type": a.adapter_type,
                    "ipv4": a.ipv4,
                    "enabled": a.name not in self.disabled,
                    "speed": self._meters[a.name].rate() if live and a.name in self._meters else 0.0,
                    "latency_ms": self._latency.get(a.name),
                }
                for a in self.adapters
            ]
            speed = sum(a["speed"] for a in adapters)
            return {
                "status": self.status,
                "message": self.message,
                "scanning": self.scanning,
                "filename": Path(self.output_path).name if self.output_path else "",
                "total": self.total,
                "downloaded": self.downloaded,
                "speed": speed,
                "eta": eta_seconds(self.total, self.downloaded, speed),
                "chunks_done": self.chunks_done,
                "chunks_total": len(self.chunks),
                "cells": chunk_cells(self.chunks),
                "adapters": adapters,
            }
