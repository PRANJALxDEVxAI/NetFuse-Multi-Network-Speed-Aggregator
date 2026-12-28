import sqlite3

from netfuse.utils.paths import app_data_dir

SCHEMA = """
CREATE TABLE IF NOT EXISTS downloads (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    finished_at TEXT DEFAULT CURRENT_TIMESTAMP,
    url TEXT NOT NULL,
    path TEXT NOT NULL,
    size INTEGER NOT NULL,
    seconds REAL NOT NULL,
    adapters TEXT NOT NULL
)
"""


def connect(path=None) -> sqlite3.Connection:
    connection = sqlite3.connect(path or app_data_dir() / "history.db")
    connection.execute(SCHEMA)
    return connection
