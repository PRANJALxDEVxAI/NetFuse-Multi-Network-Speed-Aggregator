
import sys
import time

from PySide6.QtWidgets import QApplication

from netfuse.ui.main_window import MainWindow
from netfuse.api.download_worker import DownloadWorker
from netfuse.network.adapter_detector import get_usable_adapters


def run_app() -> int:
    app = QApplication(sys.argv)

    window = MainWindow()
    dashboard = window.dashboard

    adapters = get_usable_adapters()

    adapter_map = {
        "wifi": None,
        "ethernet": None,
        "tethering": None,
    }

    for adapter in adapters:
        if adapter.adapter_type == "WIFI":
            adapter_map["wifi"] = adapter
        elif adapter.adapter_type == "ETHERNET":
            adapter_map["ethernet"] = adapter
        elif adapter.adapter_type == "USB_TETHERING":
            adapter_map["tethering"] = adapter

    dashboard.configure_adapters(adapter_map)

    dashboard.download_requested.connect(
        lambda url, output: start_download(url, output)
    )

    dashboard.toggle_adapter.connect(
        lambda adapter_id, enabled:
        dashboard.set_adapter_selection(adapter_id, enabled)
    )

    worker_state = {"worker": None}

    def update_progress(received, total):
        elapsed = max(time.monotonic() - start_time[0], 0.001)
        speed = (received / (1024 * 1024)) / elapsed * 8

        dashboard.apply_download_progress(
            received,
            total,
            speed,
        )

    start_time = [time.monotonic()]

    def start_download(url, output):
        if worker_state["worker"] is not None:
            if worker_state["worker"].isRunning():
                dashboard.set_status("A download is already running.")
                return

        selected = [
            adapter_map[key]
            for key in ("wifi", "ethernet", "tethering")
            if adapter_map[key] is not None
            and dashboard.is_adapter_selected(key)
        ]

        if not selected:
            dashboard.set_status("Select at least one connected adapter.")
            return

        start_time[0] = time.monotonic()

        dashboard.set_download_started(output)

        worker = DownloadWorker(
            url=url,
            output_path=output,
            adapters=selected,
        )

        worker.progress.connect(update_progress)

        worker.completed.connect(
            lambda result: dashboard.set_download_completed(result)
        )

        worker.failed.connect(
            lambda error: dashboard.set_status(f"Download failed: {error}")
        )

        worker.finished.connect(
            lambda: dashboard.set_worker_finished()
        )

        worker_state["worker"] = worker
        worker.start()

    window.show()

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(run_app())
