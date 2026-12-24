from collections import deque
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QFrame


class BandwidthGraph(QFrame):
    def __init__(self, max_points: int = 40, parent=None):
        super().__init__(parent)
        self.setObjectName("Card")
        self.setMinimumHeight(270)
        self.max_points = max_points

        self.total_hist = deque([0.0] * max_points, maxlen=max_points)
        self.wifi_hist = deque([0.0] * max_points, maxlen=max_points)
        self.eth_hist = deque([0.0] * max_points, maxlen=max_points)
        self.tether_hist = deque([0.0] * max_points, maxlen=max_points)

    def push_sample(self, wifi: float, eth: float, tether: float) -> None:
        self.wifi_hist.append(wifi)
        self.eth_hist.append(eth)
        self.tether_hist.append(tether)
        self.total_hist.append(wifi + eth + tether)
        self.update()

    def _draw_series(self, painter: QPainter, series, color: QColor, width: float, rect) -> None:
        if len(series) < 2:
            return
        max_val = max(max(self.total_hist), 100.0)
        pen = QPen(color, width)
        pen.setCapStyle(Qt.PenCapStyle.RoundCalligraphyCap)
        painter.setPen(pen)

        step_x = rect.width() / (self.max_points - 1)
        for i in range(len(series) - 1):
            x1 = rect.left() + i * step_x
            y1 = rect.bottom() - (series[i] / max_val) * rect.height()
            x2 = rect.left() + (i + 1) * step_x
            y2 = rect.bottom() - (series[i + 1] / max_val) * rect.height()
            painter.drawLine(int(x1), int(y1), int(x2), int(y2))

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        plot = self.rect().adjusted(24, 48, -24, -44)

        # Grid lines
        grid_pen = QPen(QColor("#223247"), 1, Qt.PenStyle.DashLine)
        painter.setPen(grid_pen)
        for row in range(4):
            y = plot.top() + (plot.height() * row / 3)
            painter.drawLine(plot.left(), int(y), plot.right(), int(y))

        # Series: Wi-Fi (blue), Ethernet (green), Tethering (amber), Fused (cyan)
        self._draw_series(painter, self.wifi_hist, QColor("#38bdf8"), 2.0, plot)
        self._draw_series(painter, self.eth_hist, QColor("#22c55e"), 2.0, plot)
        self._draw_series(painter, self.tether_hist, QColor("#f59e0b"), 2.0, plot)
        self._draw_series(painter, self.total_hist, QColor("#46e6d4"), 3.2, plot)

        painter.setPen(QColor("#9fb3c8"))
        painter.drawText(20, 26, "REAL-TIME BANDWIDTH FUSION GRAPH (Mbps)")
        latest = self.total_hist[-1] if self.total_hist else 0.0
        painter.setPen(QColor("#46e6d4"))
        painter.drawText(plot.right() - 170, 26, f"Total Bonded: {latest:.1f} Mbps")
