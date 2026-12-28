from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from netfuse.core.state import Status
from netfuse.ui.widgets.adapter_card import AdapterCard
from netfuse.ui.widgets.bandwidth_graph import BandwidthGraph
from netfuse.ui.widgets.chunk_grid import PENDING, ChunkGrid
from netfuse.utils.helpers import format_eta, format_size, to_mbps

ACCENTS = ["#38bdf8", "#22c55e", "#f59e0b", "#a78bfa", "#f472b6"]
TYPE_NAMES = {"WIFI": "Wi-Fi", "ETHERNET": "Ethernet", "USB_TETHERING": "USB tethering"}


class DashboardView(QWidget):
    start_requested = Signal(str, str, str)  # url, folder, expected sha-256
    cancel_requested = Signal()
    refresh_requested = Signal()
    toggle_adapter = Signal(str, bool)
    toggle_pause = Signal()
    turbo_requested = Signal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.cards = {}
        self.accents = {}
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 12, 16, 12)
        root.setSpacing(14)

        # New download form
        form_card = QFrame(objectName="Card")
        form = QGridLayout(form_card)
        self.url_edit = QLineEdit(placeholderText="Paste a download link (http or https)")
        self.folder_edit = QLineEdit(placeholderText="Save to folder")
        self.sha_edit = QLineEdit(placeholderText="SHA-256 (optional)")
        browse_btn = QPushButton("Browse")
        browse_btn.clicked.connect(self._browse)
        self.start_btn = QPushButton("Start download")
        self.start_btn.clicked.connect(self._start)
        self.url_edit.returnPressed.connect(self._start)
        form.addWidget(self.url_edit, 0, 0, 1, 2)
        form.addWidget(self.start_btn, 0, 2)
        form.addWidget(self.folder_edit, 1, 0)
        form.addWidget(self.sha_edit, 1, 1)
        form.addWidget(browse_btn, 1, 2)
        root.addWidget(form_card)

        # Speed + active download
        top_row = QHBoxLayout()
        top_row.setSpacing(14)

        speed_card = QFrame(objectName="Card")
        speed_layout = QVBoxLayout(speed_card)
        speed_layout.addWidget(QLabel("COMBINED DOWNLOAD SPEED", objectName="Muted"))
        speed_line = QHBoxLayout()
        self.speed_label = QLabel("0.0 Mbps", objectName="SpeedValue")
        self.state_badge = QLabel("IDLE", objectName="BadgeActive")
        speed_line.addWidget(self.speed_label)
        speed_line.addWidget(self.state_badge)
        speed_line.addStretch()
        speed_layout.addLayout(speed_line)

        dl_card = QFrame(objectName="Card")
        dl_layout = QVBoxLayout(dl_card)
        self.file_label = QLabel("No active download")
        self.file_label.setStyleSheet("font-weight: 700;")
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.eta_label = QLabel("", objectName="Muted")
        self.message_label = QLabel("", objectName="Muted", wordWrap=True)

        btn_row = QHBoxLayout()
        self.pause_btn = QPushButton("Pause")
        self.pause_btn.clicked.connect(self.toggle_pause.emit)
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.clicked.connect(self.cancel_requested.emit)
        btn_row.addWidget(self.message_label, 1)
        btn_row.addWidget(self.pause_btn)
        btn_row.addWidget(self.cancel_btn)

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

        left_card = QFrame(objectName="Card")
        left_layout = QVBoxLayout(left_card)
        self.interfaces_label = QLabel("NETWORK ADAPTERS", objectName="Muted")
        left_layout.addWidget(self.interfaces_label)
        self.cards_layout = QVBoxLayout()
        left_layout.addLayout(self.cards_layout)
        left_layout.addStretch()
        rescan_btn = QPushButton("Rescan adapters")
        rescan_btn.clicked.connect(self.refresh_requested.emit)
        left_layout.addWidget(rescan_btn)

        self.graph = BandwidthGraph()

        right_card = QFrame(objectName="Card")
        right_layout = QVBoxLayout(right_card)
        self.chunk_grid = ChunkGrid()
        self.chunks_label = QLabel("Chunks completed: 0 / 0", objectName="Muted")
        self.turbo_btn = QPushButton("Boost Mode (Turbo): off", checkable=True)
        self.turbo_btn.setToolTip("Opens several connections on each adapter")
        self.turbo_btn.toggled.connect(self._turbo)
        right_layout.addWidget(self.chunk_grid)
        right_layout.addWidget(self.chunks_label)
        right_layout.addStretch()
        right_layout.addWidget(self.turbo_btn)

        grid.addWidget(left_card, 0, 0)
        grid.addWidget(self.graph, 0, 1)
        grid.addWidget(right_card, 0, 2)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 2)
        grid.setColumnStretch(2, 1)
        root.addLayout(grid, 1)

    def _browse(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Save to", self.folder_edit.text())
        if folder:
            self.folder_edit.setText(folder)

    def _start(self) -> None:
        self.start_requested.emit(
            self.url_edit.text(), self.folder_edit.text(), self.sha_edit.text()
        )

    def _turbo(self, on: bool) -> None:
        self.turbo_btn.setText(f"Boost Mode (Turbo): {'on' if on else 'off'}")
        self.turbo_requested.emit(on)

    def _sync_cards(self, adapters: list) -> None:
        names = [a["name"] for a in adapters]
        for name in list(self.cards):
            if name not in names:
                self.cards.pop(name).deleteLater()
        for adapter in adapters:
            name = adapter["name"]
            if name in self.cards:
                continue
            accent = self.accents.setdefault(name, ACCENTS[len(self.accents) % len(ACCENTS)])
            meta = f"{TYPE_NAMES.get(adapter['type'], adapter['type'])} · {adapter['ipv4']}"
            card = AdapterCard(name, name, meta, accent)
            card.toggle.setChecked(adapter["enabled"])
            card.toggled.connect(self.toggle_adapter.emit)
            self.cards[name] = card
            self.cards_layout.addWidget(card)

    def apply_telemetry(self, data: dict) -> None:
        status = data["status"]
        self._sync_cards(data["adapters"])

        samples = {}
        for adapter in data["adapters"]:
            speed = to_mbps(adapter["speed"])
            self.cards[adapter["name"]].update_metrics(speed, adapter["latency_ms"], adapter["enabled"])
            samples[adapter["name"]] = (speed, self.accents[adapter["name"]])
        active = sum(a["enabled"] for a in data["adapters"])
        self.interfaces_label.setText(
            "SCANNING ADAPTERS..." if data["scanning"] and not data["adapters"]
            else f"NETWORK ADAPTERS ({active}/{len(data['adapters'])} ON)"
        )

        self.speed_label.setText(f"{to_mbps(data['speed']):.1f} Mbps")
        self.state_badge.setText(status.value.upper())
        self.file_label.setText(data["filename"] or "No active download")
        total, done = data["total"], data["downloaded"]
        percent = 100 if status == Status.COMPLETED else (done * 100 // total if total else 0)
        self.progress_bar.setValue(min(100, percent))
        self.eta_label.setText(
            f"{format_size(done)} / {format_size(total) if total else 'unknown'}"
            f" · ETA: {format_eta(data['eta'])}"
            if data["filename"] else ""
        )
        self.message_label.setText(data["message"])

        self.chunks_label.setText(f"Chunks completed: {data['chunks_done']} / {data['chunks_total']}")
        self.chunk_grid.set_chunks([
            PENDING if state == "pending"
            else "#e6edf3" if state == "active"
            else self.accents.get(name, "#64748b")  # grey = kept from a previous run
            for state, name in data["cells"]
        ])
        if status == Status.DOWNLOADING or any(self.graph.total_hist):
            self.graph.push_sample(samples)

        stopped = status in (Status.PAUSED, Status.ERROR)
        self.start_btn.setEnabled(not status.busy)
        self.pause_btn.setText("Resume" if stopped else "Pause")
        self.pause_btn.setEnabled(
            status in (Status.STARTING, Status.DOWNLOADING) or (stopped and bool(data["filename"]))
        )
        self.cancel_btn.setEnabled(status.busy or (stopped and bool(data["filename"])))
