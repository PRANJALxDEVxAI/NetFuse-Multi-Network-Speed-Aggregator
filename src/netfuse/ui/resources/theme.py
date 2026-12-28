DARK_THEME_QSS = """
QMainWindow, QWidget#RootWidget {
    background-color: #0b121b;
    color: #e6edf3;
    font-family: "Segoe UI", "Inter", "Ubuntu", sans-serif;
}

QFrame#Card {
    background-color: #111a26;
    border: 1px solid #223247;
    border-radius: 12px;
}

QLabel#Title {
    font-size: 22px;
    font-weight: 700;
    color: #f3f7fb;
}

QLabel#Muted {
    color: #8fa3b8;
    font-size: 12px;
}

QLabel#SpeedValue {
    font-size: 38px;
    font-weight: 800;
    color: #46e6d4;
}

QLabel#BadgeActive {
    background-color: #10383a;
    color: #5bf2df;
    border: 1px solid #1f7a74;
    border-radius: 6px;
    padding: 4px 10px;
    font-size: 11px;
    font-weight: 700;
}

QLabel#BadgeBoost {
    background-color: #132c24;
    color: #6ee7a8;
    border: 1px solid #256849;
    border-radius: 6px;
    padding: 4px 10px;
    font-size: 11px;
    font-weight: 700;
}

QLabel#CorePill {
    background-color: #132a24;
    color: #79e6b0;
    border: 1px solid #285e47;
    border-radius: 14px;
    padding: 6px 14px;
    font-size: 12px;
    font-weight: 600;
}

QLabel { color: #e6edf3; }

QLineEdit {
    background-color: #0b121b;
    color: #e6edf3;
    border: 1px solid #2b3f59;
    border-radius: 8px;
    padding: 8px 10px;
}

QPushButton:disabled { color: #5b6b7f; }

QPushButton:checked { background-color: #132c24; border-color: #256849; color: #6ee7a8; }

QPushButton {
    background-color: #182434;
    color: #dce6f0;
    border: 1px solid #2b3f59;
    border-radius: 8px;
    padding: 8px 14px;
    font-weight: 600;
}

QPushButton:hover {
    background-color: #203147;
    border-color: #3d5a80;
}

QProgressBar {
    background-color: #182434;
    border: 1px solid #283a52;
    border-radius: 6px;
    height: 12px;
    color: #ffffff;
    text-align: center;
}

QProgressBar::chunk {
    background: qlineargradient(
        x1:0, y1:0, x2:1, y2:0,
        stop:0 #3b82f6, stop:0.55 #22c55e, stop:1 #38bdf8
    );
    border-radius: 5px;
}
"""
