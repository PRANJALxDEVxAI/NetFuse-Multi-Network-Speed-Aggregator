import time
from collections import deque


class SpeedMeter:
    """Bytes per second over a short sliding window."""

    def __init__(self, window: float = 2.0):
        self.window = window
        self.samples = deque()
        self.started = time.monotonic()

    def add(self, count: int) -> None:
        self.samples.append((time.monotonic(), count))
        self._trim()

    def rate(self) -> float:
        self._trim()
        span = min(self.window, max(time.monotonic() - self.started, 0.25))
        return max(0.0, sum(count for _, count in self.samples) / span)

    def _trim(self) -> None:
        cutoff = time.monotonic() - self.window
        while self.samples and self.samples[0][0] < cutoff:
            self.samples.popleft()
