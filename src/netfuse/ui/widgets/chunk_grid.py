from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QFrame

PENDING = "#1e2d40"


class ChunkGrid(QFrame):
    """Each cell takes the colour of the adapter that downloaded it."""

    def __init__(self, cols: int = 10, rows: int = 6, parent=None):
        super().__init__(parent)
        self.setObjectName("Card")
        self.cols = cols
        self.rows = rows
        self.colors = [PENDING] * (cols * rows)
        self.setMinimumHeight(140)

    def set_chunks(self, colors: list[str]) -> None:
        self.colors = colors[: self.cols * self.rows]
        self.update()

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        painter.setPen(QColor("#9fb3c8"))
        painter.drawText(16, 24, "Chunks by adapter")

        gap = 5
        top_offset = 36
        cell_w = (self.width() - 32 - gap * (self.cols - 1)) / self.cols
        cell_h = (self.height() - top_offset - 14 - gap * (self.rows - 1)) / self.rows

        for idx, color in enumerate(self.colors):
            r, c = divmod(idx, self.cols)
            x = 16 + c * (cell_w + gap)
            y = top_offset + r * (cell_h + gap)
            painter.fillRect(int(x), int(y), int(cell_w), int(cell_h), QColor(color))
