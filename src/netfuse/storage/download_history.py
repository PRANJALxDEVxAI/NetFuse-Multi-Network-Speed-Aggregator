from contextlib import closing

from netfuse.storage.database import connect


def add_download(url, path, size, seconds, adapters, db_path=None) -> None:
    with closing(connect(db_path)) as db, db:
        db.execute(
            "INSERT INTO downloads (url, path, size, seconds, adapters) VALUES (?, ?, ?, ?, ?)",
            (url, str(path), size, seconds, ", ".join(adapters)),
        )


def recent_downloads(limit=20, db_path=None) -> list[tuple]:
    with closing(connect(db_path)) as db:
        return db.execute(
            "SELECT finished_at, path, size, seconds, adapters FROM downloads "
            "ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
