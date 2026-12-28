import sys

from PySide6.QtWidgets import QApplication

from netfuse.core.controller import Controller
from netfuse.core.engine import DownloadEngine
from netfuse.ui.main_window import MainWindow


def run_app() -> int:
    app = QApplication(sys.argv)
    engine = DownloadEngine()
    window = MainWindow()
    window.controller = Controller(window.dashboard, engine, window)
    app.aboutToQuit.connect(engine.shutdown)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(run_app())
