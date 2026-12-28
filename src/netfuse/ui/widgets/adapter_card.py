from PySide6.QtCore import Signal
from PySide6.QtWidgets import QCheckBox, QFrame, QHBoxLayout, QLabel, QVBoxLayout


class AdapterCard(QFrame):
    toggled = Signal(str, bool)

    def __init__(self, adapter_id: str, name: str, meta: str, accent: str, parent=None):
        super().__init__(parent)
        self.adapter_id = adapter_id
        self.meta = meta
        self.setObjectName("Card")
        self.setStyleSheet(f"QFrame#Card {{ border-left: 4px solid {accent}; }}")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(4)

        top = QHBoxLayout()
        self.name_label = QLabel(name)
        self.name_label.setStyleSheet("font-weight: 700; font-size: 13px; color: #f0f6fc;")

        self.toggle = QCheckBox()
        self.toggle.setChecked(True)
        self.toggle.toggled.connect(lambda on: self.toggled.emit(self.adapter_id, on))

        top.addWidget(self.name_label)
        top.addStretch()
        top.addWidget(self.toggle)

        self.speed_label = QLabel("Ready")
        self.speed_label.setStyleSheet(f"color: {accent}; font-size: 12px; font-weight: 600;")

        self.meta_label = QLabel(meta)
        self.meta_label.setObjectName("Muted")

        layout.addLayout(top)
        layout.addWidget(self.speed_label)
        layout.addWidget(self.meta_label)

    def update_metrics(self, speed_mbps: float, latency_ms, enabled: bool) -> None:
        if not enabled:
            status = "Off"
        elif speed_mbps > 0:
            status = f"Downloading · {speed_mbps:.1f} Mbps"
        else:
            status = "Ready"
        self.speed_label.setText(status)
        latency = f" · {latency_ms:.0f} ms" if latency_ms is not None else ""
        self.meta_label.setText(self.meta + latency)
