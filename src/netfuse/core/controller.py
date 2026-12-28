"""Wires the dashboard's signals to the engine and refreshes it on a timer."""

from PySide6.QtCore import QObject, QTimer

from netfuse.core.engine import DownloadEngine
from netfuse.core.state import Status


class Controller(QObject):
    def __init__(self, dashboard, engine: DownloadEngine, parent=None):
        super().__init__(parent)
        self.view = dashboard
        self.engine = engine
        dashboard.folder_edit.setText(engine.config.download_dir)

        dashboard.start_requested.connect(engine.start)
        dashboard.toggle_pause.connect(self._toggle_pause)
        dashboard.cancel_requested.connect(engine.cancel)
        dashboard.toggle_adapter.connect(engine.set_enabled)
        dashboard.turbo_requested.connect(engine.set_turbo)
        dashboard.refresh_requested.connect(engine.refresh_adapters)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(500)
        engine.refresh_adapters()
        self.refresh()

    def _toggle_pause(self) -> None:
        if self.engine.status == Status.PAUSED or self.engine.status == Status.ERROR:
            self.engine.resume()
        else:
            self.engine.pause()

    def refresh(self) -> None:
        self.view.apply_telemetry(self.engine.snapshot())
