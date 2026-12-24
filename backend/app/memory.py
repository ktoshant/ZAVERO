import sqlite3
from datetime import datetime, timezone
from .config import settings, project_path

DB_PATH = project_path(settings.sqlite_path)

def _connect():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection

def init_memory():
    with _connect() as db:
        db.execute('''
            CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        ''')

def save_memory(content: str) -> dict:
    content = content.strip()
    if not content:
        raise ValueError("Memory cannot be empty.")
    if len(content) > 2000:
        raise ValueError("Memory must be 2000 characters or fewer.")
    with _connect() as db:
        cursor = db.execute(
            "INSERT INTO memories(content, created_at) VALUES (?, ?)",
            (content, datetime.now(timezone.utc).isoformat())
        )
        return {"id": cursor.lastrowid, "content": content}

def list_memories() -> list[dict]:
    with _connect() as db:
        rows = db.execute(
            "SELECT id, content, created_at FROM memories ORDER BY id DESC"
        ).fetchall()
    return [dict(row) for row in rows]

def delete_memory(memory_id: int) -> bool:
    with _connect() as db:
        cursor = db.execute("DELETE FROM memories WHERE id = ?", (memory_id,))
        return cursor.rowcount > 0

def recall_memories(limit: int = 10) -> list[str]:
    with _connect() as db:
        rows = db.execute(
            "SELECT content FROM memories ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    return [row["content"] for row in rows]
