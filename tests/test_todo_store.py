from pathlib import Path

from codex_automation_assistant.todo_store import (
    create_task,
    delete_task,
    init_db,
    list_tasks,
    update_task,
)


def test_create_and_list_task(tmp_path: Path) -> None:
    db_path = tmp_path / "todo.db"
    init_db(db_path)

    create_task(
        db_path,
        {
            "title": "업무 정리",
            "category": "work",
            "status": "todo",
            "priority": "high",
            "description": "오늘 할 일 정리",
        },
    )

    tasks = list_tasks(db_path)
    assert len(tasks) == 1
    assert tasks[0]["title"] == "업무 정리"
    assert tasks[0]["category"] == "work"


def test_update_task_status(tmp_path: Path) -> None:
    db_path = tmp_path / "todo.db"
    init_db(db_path)
    task = create_task(
        db_path,
        {
            "title": "Codex로 자동화 설계",
            "category": "codex",
            "status": "todo",
            "priority": "medium",
        },
    )

    updated = update_task(db_path, task["id"], {"status": "doing", "priority": "high"})
    assert updated is not None
    assert updated["status"] == "doing"
    assert updated["priority"] == "high"


def test_delete_task(tmp_path: Path) -> None:
    db_path = tmp_path / "todo.db"
    init_db(db_path)
    task = create_task(
        db_path,
        {
            "title": "삭제 대상",
            "category": "work",
            "status": "todo",
            "priority": "low",
        },
    )

    assert delete_task(db_path, task["id"]) is True
    assert list_tasks(db_path) == []
