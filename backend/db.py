"""SQLite 元数据存储。"""
import sqlite3
import threading
import time
import uuid

from .config import DB_PATH

_lock = threading.Lock()
_conn: sqlite3.Connection | None = None


def get_conn() -> sqlite3.Connection:
    global _conn
    if _conn is None:
        _conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
        _conn.execute(
            """CREATE TABLE IF NOT EXISTS images (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                file_id TEXT UNIQUE NOT NULL,
                filename TEXT NOT NULL,
                ext TEXT,
                source_label TEXT DEFAULT '',
                vector_id INTEGER NOT NULL,
                created_at REAL NOT NULL
            )"""
        )
        _conn.commit()
    return _conn


def insert_image(filename: str, ext: str, source_label: str, vector_id: int) -> str:
    file_id = uuid.uuid4().hex
    with _lock:
        get_conn().execute(
            "INSERT INTO images (file_id, filename, ext, source_label, vector_id, created_at) VALUES (?,?,?,?,?,?)",
            (file_id, filename, ext, source_label, vector_id, time.time()),
        )
        get_conn().commit()
    return file_id


def get_file(file_id: str):
    row = get_conn().execute(
        "SELECT file_id, filename, ext, source_label, vector_id, created_at FROM images WHERE file_id=?",
        (file_id,),
    ).fetchone()
    if not row:
        return None
    keys = ["file_id", "filename", "ext", "source_label", "vector_id", "created_at"]
    return dict(zip(keys, row))
