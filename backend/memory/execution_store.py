
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

from backend.memory.store import DB_PATH


def _timestamp():
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def _get_connection():
    """Open and reliably close a SQLite connection."""
    connection = sqlite3.connect(DB_PATH)

    try:
        connection.row_factory = sqlite3.Row
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_execution_store():
    """Create execution storage tables if they do not exist."""

    with _get_connection() as connection:
        connection.execute("PRAGMA foreign_keys = ON")

        connection.execute("""
            CREATE TABLE IF NOT EXISTS execution_plans (
                execution_id TEXT PRIMARY KEY,
                original_request TEXT NOT NULL,
                plan_json TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS execution_tasks (
                execution_id TEXT NOT NULL,
                task_id TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                result_json TEXT,
                approval_id TEXT,
                updated_at TEXT NOT NULL,
                PRIMARY KEY (execution_id, task_id),
                FOREIGN KEY (execution_id)
                    REFERENCES execution_plans(execution_id)
                    ON DELETE CASCADE
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_execution_status
            ON execution_plans(status)
        """)


def save_execution_plan(execution_id: str, plan: dict):
    """Save a new execution plan and initialize its task records."""

    if not isinstance(execution_id, str) or not execution_id.strip():
        raise ValueError("Execution ID is required.")

    if not isinstance(plan, dict):
        raise ValueError("Execution plan must be a dictionary.")

    original_request = plan.get("original_request")
    tasks = plan.get("tasks")

    if not isinstance(original_request, str) or not original_request.strip():
        raise ValueError("Original request is required.")

    if not isinstance(tasks, list):
        raise ValueError("Plan must contain a tasks list.")

    task_ids = []

    for task in tasks:
        if not isinstance(task, dict):
            raise ValueError("Every task must be a dictionary.")

        task_id = task.get("task_id")

        if not isinstance(task_id, str) or not task_id.strip():
            raise ValueError("Every task must have a valid task ID.")

        if task_id in task_ids:
            raise ValueError(f"Duplicate task ID: {task_id}")

        task_ids.append(task_id)

    timestamp = _timestamp()
    plan_json = json.dumps(plan)

    with _get_connection() as connection:
        connection.execute("PRAGMA foreign_keys = ON")

        connection.execute(
            """
            INSERT INTO execution_plans (
                execution_id,
                original_request,
                plan_json,
                status,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, 'pending', ?, ?)
            """,
            (
                execution_id,
                original_request,
                plan_json,
                timestamp,
                timestamp,
            ),
        )

        for task_id in task_ids:
            connection.execute(
                """
                INSERT INTO execution_tasks (
                    execution_id,
                    task_id,
                    status,
                    result_json,
                    approval_id,
                    updated_at
                )
                VALUES (?, ?, 'pending', NULL, NULL, ?)
                """,
                (execution_id, task_id, timestamp),
            )

    return get_execution_plan(execution_id)


def get_execution_plan(execution_id: str):
    """Retrieve a saved execution plan and its task states."""

    with _get_connection() as connection:
        plan_row = connection.execute(
            """
            SELECT *
            FROM execution_plans
            WHERE execution_id = ?
            """,
            (execution_id,),
        ).fetchone()

        if plan_row is None:
            return None

        task_rows = connection.execute(
            """
            SELECT task_id, status, result_json, approval_id, updated_at
            FROM execution_tasks
            WHERE execution_id = ?
            ORDER BY rowid
            """,
            (execution_id,),
        ).fetchall()

        plan = json.loads(plan_row["plan_json"])

        task_states = {}

        for row in task_rows:
            task_states[row["task_id"]] = {
                "status": row["status"],
                "result": (
                    json.loads(row["result_json"])
                    if row["result_json"]
                    else None
                ),
                "approval_id": row["approval_id"],
                "updated_at": row["updated_at"],
            }

        return {
            "execution_id": plan_row["execution_id"],
            "original_request": plan_row["original_request"],
            "plan": plan,
            "total_tasks": len(task_states),
            "status": plan_row["status"],
            "created_at": plan_row["created_at"],
            "updated_at": plan_row["updated_at"],
            "task_states": task_states,
        }


def update_execution_task(
    execution_id: str,
    task_id: str,
    status: str,
    result: dict | str | None = None,
    approval_id: str | None = None,
):
    """Update one task's execution state."""

    if not isinstance(status, str) or not status.strip():
        raise ValueError("Task status is required.")

    result_json = (
        json.dumps(result)
        if result is not None
        else None
    )

    timestamp = _timestamp()

    with _get_connection() as connection:
        cursor = connection.execute(
            """
            UPDATE execution_tasks
            SET status = ?,
                result_json = ?,
                approval_id = ?,
                updated_at = ?
            WHERE execution_id = ?
              AND task_id = ?
            """,
            (
                status,
                result_json,
                approval_id,
                timestamp,
                execution_id,
                task_id,
            ),
        )

        if cursor.rowcount == 0:
            raise ValueError("Execution task was not found.")

        connection.execute(
            """
            UPDATE execution_plans
            SET updated_at = ?
            WHERE execution_id = ?
            """,
            (timestamp, execution_id),
        )


def update_execution_status(execution_id: str, status: str):
    """Update the overall execution status."""

    if not isinstance(status, str) or not status.strip():
        raise ValueError("Execution status is required.")

    with _get_connection() as connection:
        cursor = connection.execute(
            """
            UPDATE execution_plans
            SET status = ?,
                updated_at = ?
            WHERE execution_id = ?
            """,
            (status, _timestamp(), execution_id),
        )

        if cursor.rowcount == 0:
            raise ValueError("Execution plan was not found.")
