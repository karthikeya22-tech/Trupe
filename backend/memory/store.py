
import sqlite3
from pathlib import Path


# Shared SQLite database path
DB_PATH = Path(__file__).resolve().parent / "trupe_memory.db"


def initialize_memory():
    """Create the conversation memory table if it does not exist."""

    with sqlite3.connect(DB_PATH) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_session
            ON conversations(session_id, id)
        """)


def save_message(session_id: str, role: str, content: str):
    """Save a conversation message."""

    with sqlite3.connect(DB_PATH) as connection:
        connection.execute(
            """
            INSERT INTO conversations
            (session_id, role, content)
            VALUES (?, ?, ?)
            """,
            (session_id, role, content)
        )


def get_history(session_id: str, limit: int = 20):
    """Retrieve recent conversation history in chronological order."""

    with sqlite3.connect(DB_PATH) as connection:
        rows = connection.execute(
            """
            SELECT role, content
            FROM conversations
            WHERE session_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (session_id, limit)
        ).fetchall()

    return [
        {"role": role, "content": content}
        for role, content in reversed(rows)
    ]
