"""Persistent storage for TRUPE personal memories."""

import sqlite3
from pathlib import Path
from typing import Iterable


DB_PATH = Path(__file__).resolve().parent / "trupe_memory.db"


def initialize_personal_memory(db_path: Path | str | None = None) -> None:
    """Create the personal memory table without changing conversation tables."""
    path = Path(db_path) if db_path is not None else DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(path) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS personal_memories (
                memory_id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL,
                key TEXT NOT NULL,
                value TEXT NOT NULL,
                confidence REAL NOT NULL DEFAULT 0.8,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(category, key)
            )
            """
        )
        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_personal_memories_category
            ON personal_memories(category)
            """
        )
        legacy = connection.execute(
            """
            SELECT 1
            FROM sqlite_master
            WHERE type = 'table' AND name = 'user_profile'
            """
        ).fetchone()
        if legacy:
            legacy_categories = {
                "name": "profile",
                "education": "education",
                "learning": "education",
                "career_goal": "career",
                "favorite_language": "preference",
                "preference": "preference",
                "technical_skill": "skills",
            }
            rows = connection.execute(
                """
                SELECT fact_key, fact_value
                FROM user_profile
                """
            ).fetchall()
            for key, value in rows:
                normalized_key = str(key).strip().lower().replace(" ", "_")
                category = legacy_categories.get(
                    normalized_key, "profile"
                )
                connection.execute(
                    """
                    INSERT INTO personal_memories
                        (category, key, value, confidence)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(category, key)
                    DO NOTHING
                    """,
                    (category, normalized_key,
                     str(value).strip(), 0.95),
                )


def _validate_memory(category: str, key: str, value: str,
                     confidence: float) -> None:
    if not isinstance(category, str) or not category.strip():
        raise ValueError("Memory category cannot be empty.")
    if not isinstance(key, str) or not key.strip():
        raise ValueError("Memory key cannot be empty.")
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Memory value cannot be empty.")
    if (
        isinstance(confidence, bool)
        or not isinstance(confidence, (int, float))
        or not 0 <= float(confidence) <= 1
    ):
        raise ValueError("Memory confidence must be between 0 and 1.")


def add_memory(category: str, key: str, value: str,
               confidence: float = 0.8,
               db_path: Path | str | None = None) -> dict:
    """Create or update a memory identified by normalized category and key."""
    _validate_memory(category, key, value, confidence)
    category = category.strip().lower()
    key = key.strip().lower().replace(" ", "_")
    value = value.strip()
    confidence = float(confidence)
    path = Path(db_path) if db_path is not None else DB_PATH
    initialize_personal_memory(path)

    with sqlite3.connect(path) as connection:
        connection.execute(
            """
            INSERT INTO personal_memories
                (category, key, value, confidence)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(category, key)
            DO UPDATE SET
                value = excluded.value,
                confidence = excluded.confidence,
                updated_at = CURRENT_TIMESTAMP
            """,
            (category, key, value, confidence),
        )
        row = connection.execute(
            """
            SELECT memory_id, category, key, value, confidence,
                   created_at, updated_at
            FROM personal_memories
            WHERE category = ? AND key = ?
            """,
            (category, key),
        ).fetchone()

    return _row_to_dict(row)


def get_memory(memory_id: int,
               db_path: Path | str | None = None) -> dict | None:
    path = Path(db_path) if db_path is not None else DB_PATH
    initialize_personal_memory(path)
    with sqlite3.connect(path) as connection:
        row = connection.execute(
            """
            SELECT memory_id, category, key, value, confidence,
                   created_at, updated_at
            FROM personal_memories
            WHERE memory_id = ?
            """,
            (memory_id,),
        ).fetchone()
    return _row_to_dict(row) if row else None


def list_memories(category: str | None = None,
                  db_path: Path | str | None = None) -> list[dict]:
    path = Path(db_path) if db_path is not None else DB_PATH
    initialize_personal_memory(path)
    query = """
        SELECT memory_id, category, key, value, confidence,
               created_at, updated_at
        FROM personal_memories
    """
    parameters: tuple = ()
    if category:
        query += " WHERE category = ?"
        parameters = (category.strip().lower(),)
    query += " ORDER BY updated_at DESC, memory_id DESC"

    with sqlite3.connect(path) as connection:
        rows = connection.execute(query, parameters).fetchall()
    return [_row_to_dict(row) for row in rows]


def update_memory(memory_id: int, category: str | None = None,
                  key: str | None = None, value: str | None = None,
                  confidence: float | None = None,
                  db_path: Path | str | None = None) -> dict | None:
    existing = get_memory(memory_id, db_path)
    if existing is None:
        return None

    new_category = (
        category.strip().lower() if category is not None
        else existing["category"]
    )
    new_key = (
        key.strip().lower().replace(" ", "_") if key is not None
        else existing["key"]
    )
    new_value = value.strip() if value is not None else existing["value"]
    new_confidence = (
        float(confidence) if confidence is not None
        else existing["confidence"]
    )
    _validate_memory(
        new_category, new_key, new_value, new_confidence
    )

    path = Path(db_path) if db_path is not None else DB_PATH
    with sqlite3.connect(path) as connection:
        try:
            connection.execute(
                """
                UPDATE personal_memories
                SET category = ?, key = ?, value = ?, confidence = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE memory_id = ?
                """,
                (new_category, new_key, new_value,
                 new_confidence, memory_id),
            )
        except sqlite3.IntegrityError as error:
            raise ValueError(
                "A memory with this category and key already exists."
            ) from error
    return get_memory(memory_id, db_path)


def delete_memory(memory_id: int,
                  db_path: Path | str | None = None) -> bool:
    path = Path(db_path) if db_path is not None else DB_PATH
    initialize_personal_memory(path)
    with sqlite3.connect(path) as connection:
        cursor = connection.execute(
            "DELETE FROM personal_memories WHERE memory_id = ?",
            (memory_id,),
        )
        return cursor.rowcount > 0


def clear_memories(db_path: Path | str | None = None) -> int:
    path = Path(db_path) if db_path is not None else DB_PATH
    initialize_personal_memory(path)
    with sqlite3.connect(path) as connection:
        cursor = connection.execute("DELETE FROM personal_memories")
        return cursor.rowcount


def retrieve_relevant_memories(query: str, limit: int = 8,
                               db_path: Path | str | None = None
                               ) -> list[dict]:
    """Retrieve memories related to a query using deterministic relevance."""
    if not isinstance(query, str) or not query.strip():
        return []
    if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1:
        raise ValueError("limit must be a positive integer.")

    query_terms = _normalize_terms(query)
    scored: list[tuple[int, dict]] = []

    key_aliases = {
        "favorite_programming_language": (
            "favourite", "favorite", "language", "programming"
        ),
        "career_goal": ("career", "goal", "aspire", "aim", "engineer"),
        "education": ("study", "studying", "student", "education", "course"),
        "name": ("name", "called"),
        "preference": ("prefer", "preference", "like", "favorite", "favourite"),
    }

    for memory in list_memories(db_path=db_path):
        haystack_terms = _normalize_terms(
            " ".join((
                memory["category"],
                memory["key"].replace("_", " "),
                memory["value"],
            ))
        )
        score = len(query_terms.intersection(haystack_terms))
        for alias in key_aliases.get(memory["key"], ()):
            if alias in query.lower():
                score += 3

        if score > 0:
            score += round(memory["confidence"] * 2)
            scored.append((score, memory))

    scored.sort(
        key=lambda item: (
            item[0],
            item[1]["confidence"],
            item[1]["updated_at"] or "",
        ),
        reverse=True,
    )
    return [memory for _, memory in scored[:limit]]


def _normalize_terms(text: str) -> set[str]:
    import re
    return {
        term for term in re.findall(r"[a-z0-9]+", text.lower())
        if len(term) > 2
    }


def _row_to_dict(row: Iterable) -> dict:
    memory_id, category, key, value, confidence, created_at, updated_at = row
    return {
        "memory_id": memory_id,
        "category": category,
        "key": key,
        "value": value,
        "confidence": confidence,
        "created_at": created_at,
        "updated_at": updated_at,
    }
