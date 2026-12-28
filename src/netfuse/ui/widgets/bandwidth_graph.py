from collections import deque

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QFrame

TOTAL_COLOR = "#46e6d4"


class BandwidthGraph(QFrame):
    def __init__(self, max_points: int = 60, parent=None):
        super().__init__(parent)
        self.setObjectName("Card")
        self.setMinimumHeight(270)
        self.max_points = max_points
        self.total_hist = self._blank()
        self.series = {}  # adapter name -> (history, colour)

    def _blank(self):
        return deque([0.0] * self.max_points, maxlen=self.max_points)

    def push_sample(self, samples: dict) -> None:
        """samples maps adapter name -> (Mbps, colour)."""
        for name, (_, color) in samples.items():
            self.series.setdefault(name, (self._blank(), color))
        for name, (history, _) in self.series.items():
            history.append(samples.get(name, (0.0, None))[0])
        self.total_hist.append(sum(speed for speed, _ in samples.values()))
        self.update()

    def _draw_series(self, painter, series, color, width, rect) -> None:
        max_val = max(max(self.total_hist), 10.0)
        pen = QPen(QColor(color), width)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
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

        painter.setPen(QPen(QColor("#223247"), 1, Qt.PenStyle.DashLine))
        for row in range(4):
            y = plot.top() + (plot.height() * row / 3)
            painter.drawLine(plot.left(), int(y), plot.right(), int(y))

        for history, color in self.series.values():
            self._draw_series(painter, history, color, 2.0, plot)
        self._draw_series(painter, self.total_hist, TOTAL_COLOR, 3.2, plot)

        painter.setPen(QColor("#9fb3c8"))
        painter.drawText(20, 26, "REAL-TIME BANDWIDTH (Mbps)")
        painter.setPen(QColor(TOTAL_COLOR))
        painter.drawText(plot.right() - 120, 26, f"Total: {self.total_hist[-1]:.1f} Mbps")
