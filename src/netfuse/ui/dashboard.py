from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)
from netfuse.ui.widgets.adapter_card import AdapterCard
from netfuse.ui.widgets.bandwidth_graph import BandwidthGraph
from netfuse.ui.widgets.chunk_grid import ChunkGrid
from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QLineEdit,
    QFileDialog,
    QFormLayout,
)


class DashboardView(QWidget):
    toggle_adapter = Signal(str, bool)
    toggle_pause = Signal()
    turbo_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 12, 16, 12)
        root.setSpacing(14)

        # Top KPI + Active Download bar
        top_row = QHBoxLayout()
        top_row.setSpacing(14)

        speed_card = QFrame()
        speed_card.setObjectName("Card")
        speed_layout = QVBoxLayout(speed_card)
        speed_layout.addWidget(QLabel("COMBINED DOWNLOAD SPEED", objectName="Muted"))

        speed_line = QHBoxLayout()
        self.speed_label = QLabel("0.0 Mbps", objectName="SpeedValue")
        fused_badge = QLabel("FUSED & ACTIVE", objectName="BadgeActive")
        boost_badge = QLabel("Turbo Ready", objectName="BadgeBoost")
        speed_line.addWidget(self.speed_label)
        speed_line.addWidget(fused_badge)
        speed_line.addWidget(boost_badge)
        speed_line.addStretch()
        speed_layout.addLayout(speed_line)

        dl_card = QFrame()
        dl_card.setObjectName("Card")
        dl_layout = QVBoxLayout(dl_card)
        self.file_label = QLabel("Downloading: ubuntu-24.04-desktop-amd64.iso")
        self.file_label.setStyleSheet("font-weight: 700;")
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.eta_label = QLabel("ETA: --", objectName="Muted")

        btn_row = QHBoxLayout()
        self.pause_btn = QPushButton("Pause")
        self.pause_btn.clicked.connect(self.toggle_pause.emit)
        btn_row.addStretch()
        btn_row.addWidget(self.pause_btn)

        dl_layout.addWidget(self.file_label)
        dl_layout.addWidget(self.progress_bar)
        dl_layout.addWidget(self.eta_label)
        dl_layout.addLayout(btn_row)

        top_row.addWidget(speed_card, 1)
        top_row.addWidget(dl_card, 2)
        root.addLayout(top_row)

        # 3-column telemetry grid
        grid = QGridLayout()
        grid.setSpacing(14)

        # Left: Bonded Interfaces
        left_card = QFrame()
        left_card.setObjectName("Card")
        left_layout = QVBoxLayout(left_card)
        left_layout.addWidget(QLabel("BONDED INTERFACES (3/3 ACTIVE)", objectName="Muted"))

        self.wifi_card = AdapterCard("wifi", "Wi-Fi 6", "Wireless", "#38bdf8")
        self.eth_card = AdapterCard("ethernet", "Ethernet", "Wired", "#22c55e")
        self.tether_card = AdapterCard("tethering", "Wi-Fi Tethering", "Mobile Hotspot", "#f59e0b")

        for card in (self.wifi_card, self.eth_card, self.tether_card):
            card.toggled.connect(self.toggle_adapter.emit)
            left_layout.addWidget(card)
        left_layout.addStretch()

        # Center: Bandwidth Graph
        self.graph = BandwidthGraph()

        # Right: Chunks + Actions
        right_card = QFrame()
        right_card.setObjectName("Card")
        right_layout = QVBoxLayout(right_card)
        self.chunk_grid = ChunkGrid()
        self.chunks_label = QLabel("Chunks completed: 0 / 2000", objectName="Muted")
        turbo_btn = QPushButton("Boost Mode (Turbo)")
        turbo_btn.clicked.connect(self.turbo_requested.emit)

        right_layout.addWidget(self.chunk_grid)
        right_layout.addWidget(self.chunks_label)
        right_layout.addStretch()
        right_layout.addWidget(turbo_btn)

        grid.addWidget(left_card, 0, 0)
        grid.addWidget(self.graph, 0, 1)
        grid.addWidget(right_card, 0, 2)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 2)
        grid.setColumnStretch(2, 1)

        root.addLayout(grid)

    def apply_telemetry(self, payload: dict) -> None:
        wifi = payload["wifi"]
        eth = payload["ethernet"]
        tether = payload["tethering"]
        total = (wifi if payload["wifi_on"] else 0.0) + (eth if payload["eth_on"] else 0.0) + (
            tether if payload["tether_on"] else 0.0
        )

        self.speed_label.setText(f"{total:.1f} Mbps")
        self.progress_bar.setValue(int(payload["progress"]))
        self.eta_label.setText(f"ETA: {payload['eta_sec']}s remaining")
        self.chunks_label.setText(f"Chunks completed: {payload['chunks_done']} / {payload['chunks_total']}")

        self.wifi_card.update_metrics(wifi, 12, payload["wifi_on"])
        self.eth_card.update_metrics(eth, 7, payload["eth_on"])
        self.tether_card.update_metrics(tether, 24, payload["tether_on"])

        self.graph.push_sample(
            wifi if payload["wifi_on"] else 0.0,
            eth if payload["eth_on"] else 0.0,
            tether if payload["tether_on"] else 0.0,
        )
        self.chunk_grid.set_chunks(payload["chunk_states"])
