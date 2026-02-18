from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

VALID_CATEGORIES = {"codex", "work"}
VALID_STATUSES = {"todo", "doing", "done"}
VALID_PRIORITIES = {"high", "medium", "low"}

ALLOWED_UPDATE_FIELDS = {
    "title",
    "description",
    "category",
    "status",
    "priority",
    "due_date",
}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _connect(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Path) -> None:
    with _connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              title TEXT NOT NULL,
              description TEXT NOT NULL DEFAULT '',
              category TEXT NOT NULL,
              status TEXT NOT NULL,
              priority TEXT NOT NULL,
              due_date TEXT,
              created_at TEXT NOT NULL,
              updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_tasks_category_status ON tasks(category, status)"
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_tasks_updated_at ON tasks(updated_at)")


def _normalize_due_date(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _validate_create_payload(payload: dict[str, Any]) -> dict[str, Any]:
    title = str(payload.get("title", "")).strip()
    if not title:
        raise ValueError("title is required")

    category = str(payload.get("category", "work")).strip().lower()
    if category not in VALID_CATEGORIES:
        raise ValueError(f"category must be one of: {', '.join(sorted(VALID_CATEGORIES))}")

    status = str(payload.get("status", "todo")).strip().lower()
    if status not in VALID_STATUSES:
        raise ValueError(f"status must be one of: {', '.join(sorted(VALID_STATUSES))}")

    priority = str(payload.get("priority", "medium")).strip().lower()
    if priority not in VALID_PRIORITIES:
        raise ValueError(f"priority must be one of: {', '.join(sorted(VALID_PRIORITIES))}")

    description = str(payload.get("description", "")).strip()
    due_date = _normalize_due_date(payload.get("due_date"))
    now = _now_iso()
    return {
        "title": title,
        "description": description,
        "category": category,
        "status": status,
        "priority": priority,
        "due_date": due_date,
        "created_at": now,
        "updated_at": now,
    }


def _validate_update_payload(payload: dict[str, Any]) -> dict[str, Any]:
    cleaned: dict[str, Any] = {}
    for key, value in payload.items():
        if key not in ALLOWED_UPDATE_FIELDS:
            continue
        cleaned[key] = value

    if not cleaned:
        raise ValueError("no valid fields to update")

    validated: dict[str, Any] = {}
    if "title" in cleaned:
        title = str(cleaned["title"]).strip()
        if not title:
            raise ValueError("title cannot be empty")
        validated["title"] = title
    if "description" in cleaned:
        validated["description"] = str(cleaned["description"]).strip()
    if "category" in cleaned:
        category = str(cleaned["category"]).strip().lower()
        if category not in VALID_CATEGORIES:
            raise ValueError(f"category must be one of: {', '.join(sorted(VALID_CATEGORIES))}")
        validated["category"] = category
    if "status" in cleaned:
        status = str(cleaned["status"]).strip().lower()
        if status not in VALID_STATUSES:
            raise ValueError(f"status must be one of: {', '.join(sorted(VALID_STATUSES))}")
        validated["status"] = status
    if "priority" in cleaned:
        priority = str(cleaned["priority"]).strip().lower()
        if priority not in VALID_PRIORITIES:
            raise ValueError(f"priority must be one of: {', '.join(sorted(VALID_PRIORITIES))}")
        validated["priority"] = priority
    if "due_date" in cleaned:
        validated["due_date"] = _normalize_due_date(cleaned["due_date"])

    validated["updated_at"] = _now_iso()
    return validated


def _row_to_task(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "title": row["title"],
        "description": row["description"],
        "category": row["category"],
        "status": row["status"],
        "priority": row["priority"],
        "due_date": row["due_date"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def list_tasks(db_path: Path, category: str | None = None, status: str | None = None) -> list[dict[str, Any]]:
    clauses: list[str] = []
    params: list[Any] = []
    if category:
        category_l = category.strip().lower()
        if category_l not in VALID_CATEGORIES:
            raise ValueError(f"category must be one of: {', '.join(sorted(VALID_CATEGORIES))}")
        clauses.append("category = ?")
        params.append(category_l)
    if status:
        status_l = status.strip().lower()
        if status_l not in VALID_STATUSES:
            raise ValueError(f"status must be one of: {', '.join(sorted(VALID_STATUSES))}")
        clauses.append("status = ?")
        params.append(status_l)

    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    query = (
        "SELECT id, title, description, category, status, priority, due_date, created_at, updated_at "
        f"FROM tasks {where} ORDER BY CASE status "
        "WHEN 'doing' THEN 1 WHEN 'todo' THEN 2 ELSE 3 END, "
        "CASE priority WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END, updated_at DESC"
    )
    with _connect(db_path) as conn:
        rows = conn.execute(query, params).fetchall()
    return [_row_to_task(row) for row in rows]


def get_task(db_path: Path, task_id: int) -> dict[str, Any] | None:
    with _connect(db_path) as conn:
        row = conn.execute(
            """
            SELECT id, title, description, category, status, priority, due_date, created_at, updated_at
            FROM tasks WHERE id = ?
            """,
            (task_id,),
        ).fetchone()
    return _row_to_task(row) if row else None


def create_task(db_path: Path, payload: dict[str, Any]) -> dict[str, Any]:
    cleaned = _validate_create_payload(payload)
    with _connect(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO tasks(title, description, category, status, priority, due_date, created_at, updated_at)
            VALUES (:title, :description, :category, :status, :priority, :due_date, :created_at, :updated_at)
            """,
            cleaned,
        )
        task_id = int(cursor.lastrowid)
    task = get_task(db_path, task_id)
    if task is None:
        raise RuntimeError("failed to fetch created task")
    return task


def update_task(db_path: Path, task_id: int, payload: dict[str, Any]) -> dict[str, Any] | None:
    cleaned = _validate_update_payload(payload)
    assignments = ", ".join(f"{field} = :{field}" for field in cleaned.keys())
    params = dict(cleaned)
    params["id"] = task_id
    with _connect(db_path) as conn:
        cursor = conn.execute(f"UPDATE tasks SET {assignments} WHERE id = :id", params)
        if cursor.rowcount == 0:
            return None
    return get_task(db_path, task_id)


def delete_task(db_path: Path, task_id: int) -> bool:
    with _connect(db_path) as conn:
        cursor = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        return cursor.rowcount > 0
