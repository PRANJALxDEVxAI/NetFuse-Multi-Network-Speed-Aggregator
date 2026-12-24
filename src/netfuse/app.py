import random
import sys
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
from netfuse.ui.main_window import MainWindow


def run_app() -> int:
    app = QApplication(sys.argv)
    window = MainWindow()
    dash = window.dashboard

    state = {
        "wifi_on": True,
        "eth_on": True,
        "tether_on": True,
        "paused": False,
        "progress": 12.0,
        "chunks_done": 240,
        "chunks_total": 2000,
    }

    def on_toggle(adapter_id: str, enabled: bool) -> None:
        key = {"wifi": "wifi_on", "ethernet": "eth_on", "tethering": "tether_on"}[adapter_id]
        state[key] = enabled

    def on_pause() -> None:
        state["paused"] = not state["paused"]
        dash.pause_btn.setText("Resume" if state["paused"] else "Pause")

    dash.toggle_adapter.connect(on_toggle)
    dash.toggle_pause.connect(on_pause)

    timer = QTimer()

    def tick() -> None:
        if not state["paused"] and state["progress"] < 100.0:
            state["progress"] = min(100.0, state["progress"] + 0.6)
            state["chunks_done"] = int((state["progress"] / 100.0) * state["chunks_total"])

        wifi = random.uniform(220, 310)
        eth = random.uniform(430, 520)
        tether = random.uniform(75, 130)

        active_count = sum([state["wifi_on"], state["eth_on"], state["tether_on"]])
        chunk_states = [
            random.choice([1, 2, 3]) if i < (state["chunks_done"] % 60) else 0
            for i in range(60)
        ]

        dash.apply_telemetry({
            "wifi": wifi,
            "ethernet": eth,
            "tethering": tether,
            "wifi_on": state["wifi_on"],
            "eth_on": state["eth_on"],
            "tether_on": state["tether_on"],
            "progress": state["progress"],
            "eta_sec": max(1, int((100 - state["progress"]) * 1.4)),
            "chunks_done": state["chunks_done"],
            "chunks_total": state["chunks_total"],
            "chunk_states": chunk_states if active_count else [0] * 60,
        })

    timer.timeout.connect(tick)
    timer.start(500)

    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(run_app())
