
from PySide6.QtCore import QThread, Signal

from netfuse.downloader.multi_manager import download_multi


class DownloadWorker(QThread):
    progress = Signal(int, int)
    completed = Signal(object)
    failed = Signal(str)

    def __init__(
        self,
        url: str,
        output_path: str,
        adapters: list,
        parent=None,
    ):
        super().__init__(parent)

        self.url = url
        self.output_path = output_path
        self.adapters = adapters

    def run(self):
        try:
            result = download_multi(
                url=self.url,
                output_path=self.output_path,
                adapters=self.adapters,
                progress_callback=self._report_progress,
            )

            self.completed.emit(result)

        except Exception as error:
            self.failed.emit(str(error))

    def _report_progress(self, completed_bytes, total_bytes):
        self.progress.emit(completed_bytes, total_bytes)
