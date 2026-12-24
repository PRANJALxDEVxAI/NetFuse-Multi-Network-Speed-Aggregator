from PySide6.QtWidgets import QHBoxLayout, QLabel, QMainWindow, QWidget
from netfuse.ui.dashboard import DashboardView
from netfuse.ui.resources.theme import DARK_THEME_QSS


class MainWindow(QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("NetFuse — Multipath Network Bonding Accelerator")
        self.resize(1240, 740)
        self.setStyleSheet(DARK_THEME_QSS)

        root = QWidget()
        root.setObjectName("RootWidget")
        self.setCentralWidget(root)

        layout = root.layout()
        from PySide6.QtWidgets import QVBoxLayout
        vbox = QVBoxLayout(root)
        vbox.setContentsMargins(0, 0, 0, 0)

        header = QHBoxLayout()
        header.setContentsMargins(18, 14, 18, 4)
        title_box = QVBoxLayout()
        title_box.addWidget(QLabel("NetFuse", objectName="Title"))
        title_box.addWidget(QLabel("v1.4.2 · Multipath Network Bonding Accelerator", objectName="Muted"))

        core_pill = QLabel("Python Core · Ready", objectName="CorePill")
        header.addLayout(title_box)
        header.addStretch()
        header.addWidget(core_pill)

        self.dashboard = DashboardView()
        vbox.addLayout(header)
        vbox.addWidget(self.dashboard)
