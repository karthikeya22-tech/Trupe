
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "trupe_memory.db"


def initialize_profile():
    with sqlite3.connect(DB_PATH) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS user_profile (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fact_key TEXT NOT NULL UNIQUE,
                fact_value TEXT NOT NULL
            )
        """)


def save_fact(key: str, value: str):
    with sqlite3.connect(DB_PATH) as connection:
        connection.execute("""
            INSERT INTO user_profile (fact_key, fact_value)
            VALUES (?, ?)
            ON CONFLICT(fact_key)
            DO UPDATE SET fact_value = excluded.fact_value
        """, (key, value))


def get_profile():
    with sqlite3.connect(DB_PATH) as connection:
        rows = connection.execute("""
            SELECT fact_key, fact_value
            FROM user_profile
            ORDER BY fact_key
        """).fetchall()

    return {
        key: value
        for key, value in rows
    }


def delete_fact(key: str):
    with sqlite3.connect(DB_PATH) as connection:
        cursor = connection.execute("""
            DELETE FROM user_profile
            WHERE fact_key = ?
        """, (key,))

        return cursor.rowcount > 0


def clear_profile():
    with sqlite3.connect(DB_PATH) as connection:
        connection.execute("DELETE FROM user_profile")
