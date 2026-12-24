from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QFrame


class ChunkGrid(QFrame):
    """0 = pending, 1 = wifi, 2 = ethernet, 3 = tethering."""

    COLORS = {
        0: QColor("#1e2d40"),
        1: QColor("#38bdf8"),
        2: QColor("#22c55e"),
        3: QColor("#f59e0b"),
    }

    def __init__(self, cols: int = 10, rows: int = 6, parent=None):
        super().__init__(parent)
        self.setObjectName("Card")
        self.cols = cols
        self.rows = rows
        self.chunks = [0] * (cols * rows)
        self.setMinimumHeight(140)

    def set_chunks(self, chunks: list[int]) -> None:
        self.chunks = chunks[: self.cols * self.rows]
        self.update()

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        painter.setPen(QColor("#9fb3c8"))
        painter.drawText(16, 24, "Multi-Source Segment Allocation")

        gap = 5
        top_offset = 36
        usable_w = self.width() - 32
        usable_h = self.height() - top_offset - 14
        cell_w = (usable_w - gap * (self.cols - 1)) / self.cols
        cell_h = (usable_h - gap * (self.rows - 1)) / self.rows

        for idx, state in enumerate(self.chunks):
            r = idx // self.cols
            c = idx % self.cols
            x = 16 + c * (cell_w + gap)
            y = top_offset + r * (cell_h + gap)
            painter.fillRect(int(x), int(y), int(cell_w), int(cell_h), self.COLORS.get(state, self.COLORS[0]))
