from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QCheckBox, QFrame, QHBoxLayout, QLabel, QVBoxLayout


class AdapterCard(QFrame):
    toggled = Signal(str, bool)

    def __init__(self, adapter_id: str, name: str, meta: str, accent: str, parent=None):
        super().__init__(parent)
        self.adapter_id = adapter_id
        self._accent = accent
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
        self.toggle.stateChanged.connect(self._on_toggle)

        top.addWidget(self.name_label)
        top.addStretch()
        top.addWidget(self.toggle)

        self.speed_label = QLabel("Bonding · 0.0 Mbps")
        self.speed_label.setStyleSheet(f"color: {accent}; font-size: 12px; font-weight: 600;")

        self.meta_label = QLabel(meta)
        self.meta_label.setObjectName("Muted")

        layout.addLayout(top)
        layout.addWidget(self.speed_label)
        layout.addWidget(self.meta_label)

    def _on_toggle(self, state: int) -> None:
        self.toggled.emit(self.adapter_id, state == Qt.CheckState.Checked.value)

    def update_metrics(self, speed_mbps: float, latency_ms: int, enabled: bool) -> None:
        status = "Bonding" if enabled else "Paused"
        self.speed_label.setText(f"{status} · {speed_mbps:.1f} Mbps")
        self.meta_label.setText(f"Latency: {latency_ms}ms")
