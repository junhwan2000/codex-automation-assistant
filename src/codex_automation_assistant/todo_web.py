from __future__ import annotations

import base64
import hmac
import json
import os
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from codex_automation_assistant.todo_store import (
    VALID_CATEGORIES,
    VALID_PRIORITIES,
    VALID_STATUSES,
    create_task,
    delete_task,
    init_db,
    list_tasks,
    update_task,
)

APP_TITLE = "할 일 보드"

HTML_PAGE = """<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>할 일 보드</title>
  <style>
    :root {
      --bg-a: #fff8ee;
      --bg-b: #fde7c7;
      --paper: rgba(255, 255, 255, 0.88);
      --line: rgba(125, 75, 0, 0.2);
      --text: #2a1c0f;
      --muted: #6b4b2a;
      --primary: #f97316;
      --primary-2: #fb7185;
      --ok: #0f766e;
      --warn: #b45309;
      --mono: "IBM Plex Mono", Menlo, monospace;
      --sans: "Pretendard", "Noto Sans KR", "Apple SD Gothic Neo", sans-serif;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      min-height: 100vh;
      font-family: var(--sans);
      color: var(--text);
      background:
        radial-gradient(circle at 15% 10%, rgba(249, 115, 22, 0.22), transparent 45%),
        radial-gradient(circle at 85% 90%, rgba(251, 113, 133, 0.2), transparent 38%),
        linear-gradient(135deg, var(--bg-a), var(--bg-b));
      padding: 24px;
    }
    .layout {
      width: min(1180px, 100%);
      margin: 0 auto;
      display: grid;
      gap: 14px;
      grid-template-columns: repeat(12, 1fr);
    }
    .hero, .panel, .list {
      grid-column: 1 / -1;
      border: 1px solid var(--line);
      border-radius: 16px;
      background: var(--paper);
      padding: 16px;
      box-shadow: 0 10px 20px rgba(120, 70, 10, 0.08);
    }
    .hero h1 { margin: 0; font-size: clamp(1.4rem, 2vw + 1rem, 2rem); }
    .hero p { margin: 8px 0 0; color: var(--muted); }
    .panel {
      grid-column: span 4;
      display: grid;
      gap: 10px;
      align-content: start;
    }
    .list {
      grid-column: span 8;
      min-height: 460px;
      display: grid;
      gap: 10px;
      align-content: start;
    }
    @media (max-width: 980px) {
      .panel, .list { grid-column: 1 / -1; }
    }
    label {
      display: grid;
      gap: 4px;
      font-size: .85rem;
      color: var(--muted);
    }
    input, textarea, select {
      width: 100%;
      border: 1px solid var(--line);
      border-radius: 10px;
      padding: 10px 12px;
      background: #fff;
      color: var(--text);
      font: inherit;
    }
    textarea { min-height: 90px; resize: vertical; }
    .row {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 10px;
    }
    .button {
      border: none;
      border-radius: 10px;
      background: linear-gradient(110deg, var(--primary), var(--primary-2));
      color: #fff;
      font-weight: 700;
      padding: 10px 12px;
      cursor: pointer;
    }
    .button:hover { filter: brightness(1.05); }
    .ghost {
      background: transparent;
      color: var(--muted);
      border: 1px solid var(--line);
    }
    .toolbar {
      display: grid;
      grid-template-columns: 1fr 1fr auto;
      gap: 10px;
    }
    @media (max-width: 650px) {
      .toolbar { grid-template-columns: 1fr; }
    }
    .task {
      border: 1px solid var(--line);
      border-radius: 12px;
      padding: 12px;
      background: #fffdf9;
      display: grid;
      gap: 8px;
    }
    .task-head {
      display: flex;
      justify-content: space-between;
      gap: 8px;
      align-items: baseline;
    }
    .task-title {
      margin: 0;
      font-size: 1rem;
    }
    .meta {
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
      color: var(--muted);
      font-size: .8rem;
      font-family: var(--mono);
    }
    .actions {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }
    .small {
      border: 1px solid var(--line);
      background: #fff;
      color: var(--muted);
      border-radius: 999px;
      padding: 6px 10px;
      cursor: pointer;
      font-size: .78rem;
    }
    .small:hover { background: #fff5ea; }
    .status {
      min-height: 20px;
      color: var(--muted);
      font-size: .85rem;
    }
    .ok { color: var(--ok); }
    .err { color: var(--warn); }
    .empty {
      border: 1px dashed var(--line);
      border-radius: 12px;
      padding: 20px;
      color: var(--muted);
      text-align: center;
    }
  </style>
</head>
<body>
  <main class="layout">
    <section class="hero">
      <h1>할 일 보드</h1>
      <p>코덱스로 하고 싶은 일과 실제 업무를 한곳에서 관리합니다.</p>
    </section>

    <section class="panel">
      <h2>할 일 추가</h2>
      <form id="create-form">
        <label>제목
          <input id="title" placeholder="예: 다음 주 배포 체크리스트 정리" required>
        </label>
        <label>설명
          <textarea id="description" placeholder="세부 내용을 작성하세요"></textarea>
        </label>
        <div class="row">
          <label>분류
            <select id="category">
              <option value="codex">codex</option>
              <option value="work" selected>work</option>
            </select>
          </label>
          <label>우선순위
            <select id="priority">
              <option value="high">high</option>
              <option value="medium" selected>medium</option>
              <option value="low">low</option>
            </select>
          </label>
        </div>
        <div class="row">
          <label>상태
            <select id="status">
              <option value="todo" selected>todo</option>
              <option value="doing">doing</option>
              <option value="done">done</option>
            </select>
          </label>
          <label>마감일 (선택)
            <input id="due_date" type="date">
          </label>
        </div>
        <button class="button" type="submit">저장</button>
      </form>
      <div id="create-status" class="status"></div>
    </section>

    <section class="list">
      <h2>할 일 목록</h2>
      <div class="toolbar">
        <select id="filter-category">
          <option value="">전체 분류</option>
          <option value="codex">codex</option>
          <option value="work">work</option>
        </select>
        <select id="filter-status">
          <option value="">전체 상태</option>
          <option value="todo">todo</option>
          <option value="doing">doing</option>
          <option value="done">done</option>
        </select>
        <button id="reload" class="button ghost" type="button">새로고침</button>
      </div>
      <div id="list-status" class="status"></div>
      <div id="tasks"></div>
    </section>
  </main>

  <script>
    const tasksEl = document.getElementById("tasks");
    const createStatusEl = document.getElementById("create-status");
    const listStatusEl = document.getElementById("list-status");

    function setStatus(el, message, type = "") {
      el.textContent = message || "";
      el.className = `status ${type}`.trim();
    }

    async function request(url, options = {}) {
      const response = await fetch(url, options);
      const body = await response.json();
      if (!response.ok) {
        throw new Error(body.error || "요청 실패");
      }
      return body;
    }

    function taskCard(task) {
      const wrap = document.createElement("article");
      wrap.className = "task";
      const due = task.due_date ? ` | due:${task.due_date}` : "";
      wrap.innerHTML = `
        <div class="task-head">
          <h3 class="task-title">${task.title}</h3>
          <small>#${task.id}</small>
        </div>
        <div>${task.description ? task.description : "<em>설명 없음</em>"}</div>
        <div class="meta">
          <span>category:${task.category}</span>
          <span>status:${task.status}</span>
          <span>priority:${task.priority}</span>
          <span>${due ? due.slice(3) : "due:-"}</span>
        </div>
        <div class="actions">
          <button class="small" data-action="status" data-id="${task.id}" data-value="todo">todo</button>
          <button class="small" data-action="status" data-id="${task.id}" data-value="doing">doing</button>
          <button class="small" data-action="status" data-id="${task.id}" data-value="done">done</button>
          <button class="small" data-action="delete" data-id="${task.id}">삭제</button>
        </div>
      `;
      return wrap;
    }

    async function loadTasks() {
      setStatus(listStatusEl, "목록 불러오는 중...");
      const category = document.getElementById("filter-category").value;
      const status = document.getElementById("filter-status").value;
      const query = new URLSearchParams();
      if (category) query.set("category", category);
      if (status) query.set("status", status);
      const url = `/api/tasks${query.toString() ? `?${query.toString()}` : ""}`;
      try {
        const data = await request(url);
        tasksEl.innerHTML = "";
        if (!data.tasks.length) {
          tasksEl.innerHTML = `<div class="empty">조건에 맞는 할 일이 없습니다.</div>`;
        } else {
          data.tasks.forEach((task) => tasksEl.appendChild(taskCard(task)));
        }
        setStatus(listStatusEl, `총 ${data.tasks.length}건`, "ok");
      } catch (error) {
        setStatus(listStatusEl, error.message, "err");
      }
    }

    document.getElementById("reload").addEventListener("click", loadTasks);
    document.getElementById("filter-category").addEventListener("change", loadTasks);
    document.getElementById("filter-status").addEventListener("change", loadTasks);

    document.getElementById("create-form").addEventListener("submit", async (event) => {
      event.preventDefault();
      setStatus(createStatusEl, "저장 중...");
      const payload = {
        title: document.getElementById("title").value.trim(),
        description: document.getElementById("description").value.trim(),
        category: document.getElementById("category").value,
        priority: document.getElementById("priority").value,
        status: document.getElementById("status").value,
        due_date: document.getElementById("due_date").value || null,
      };
      try {
        await request("/api/tasks", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        document.getElementById("title").value = "";
        document.getElementById("description").value = "";
        document.getElementById("due_date").value = "";
        setStatus(createStatusEl, "저장 완료", "ok");
        await loadTasks();
      } catch (error) {
        setStatus(createStatusEl, error.message, "err");
      }
    });

    tasksEl.addEventListener("click", async (event) => {
      const target = event.target;
      if (!(target instanceof HTMLElement)) return;
      const action = target.dataset.action;
      const id = target.dataset.id;
      if (!action || !id) return;
      try {
        if (action === "delete") {
          await request(`/api/tasks/${id}`, { method: "DELETE" });
        } else if (action === "status") {
          await request(`/api/tasks/${id}`, {
            method: "PATCH",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ status: target.dataset.value }),
          });
        }
        await loadTasks();
      } catch (error) {
        setStatus(listStatusEl, error.message, "err");
      }
    });

    loadTasks();
  </script>
</body>
</html>
"""


def _parse_task_id(path: str) -> int | None:
    parts = [part for part in path.split("/") if part]
    if len(parts) == 3 and parts[0] == "api" and parts[1] == "tasks" and parts[2].isdigit():
        return int(parts[2])
    return None


def _authorized(authorization: str | None, expected_password: str) -> bool:
    if not authorization:
        return False
    if not authorization.startswith("Basic "):
        return False
    encoded = authorization[6:].strip()
    try:
        decoded = base64.b64decode(encoded).decode("utf-8")
    except Exception:  # noqa: BLE001
        return False
    if ":" not in decoded:
        return False
    _, password = decoded.split(":", 1)
    return hmac.compare_digest(password, expected_password)


def create_todo_handler(
    db_path: Path, expected_password: str | None = None
) -> type[BaseHTTPRequestHandler]:
    class TodoHandler(BaseHTTPRequestHandler):
        def _auth_required(self) -> bool:
            return bool(expected_password)

        def _ensure_auth(self) -> bool:
            if not self._auth_required():
                return True
            authorization = self.headers.get("Authorization")
            if _authorized(authorization, expected_password or ""):
                return True
            self.send_response(HTTPStatus.UNAUTHORIZED.value)
            self.send_header("WWW-Authenticate", 'Basic realm="Todo Board", charset="UTF-8"')
            self.send_header("Content-Type", "application/json; charset=utf-8")
            body = json.dumps({"error": "authentication required"}).encode("utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return False

        def _json_response(self, payload: dict, status: HTTPStatus = HTTPStatus.OK) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status.value)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _html_response(self, html: str) -> None:
            body = html.encode("utf-8")
            self.send_response(HTTPStatus.OK.value)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _read_json(self) -> dict:
            content_length = int(self.headers.get("Content-Length", "0"))
            if content_length <= 0:
                return {}
            raw = self.rfile.read(content_length)
            return json.loads(raw.decode("utf-8")) if raw else {}

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path == "/api/health":
                self._json_response({"status": "ok", "app": APP_TITLE})
                return
            if not self._ensure_auth():
                return
            if parsed.path == "/":
                self._html_response(HTML_PAGE)
                return
            if parsed.path == "/api/meta":
                self._json_response(
                    {
                        "categories": sorted(VALID_CATEGORIES),
                        "statuses": sorted(VALID_STATUSES),
                        "priorities": sorted(VALID_PRIORITIES),
                    }
                )
                return
            if parsed.path == "/api/tasks":
                query = parse_qs(parsed.query)
                category = query.get("category", [None])[0]
                status = query.get("status", [None])[0]
                tasks = list_tasks(db_path, category=category, status=status)
                self._json_response({"tasks": tasks})
                return
            self._json_response({"error": "not found"}, status=HTTPStatus.NOT_FOUND)

        def do_POST(self) -> None:  # noqa: N802
            if not self._ensure_auth():
                return
            parsed = urlparse(self.path)
            if parsed.path != "/api/tasks":
                self._json_response({"error": "not found"}, status=HTTPStatus.NOT_FOUND)
                return
            try:
                payload = self._read_json()
                task = create_task(db_path, payload)
                self._json_response({"ok": True, "task": task}, status=HTTPStatus.CREATED)
            except json.JSONDecodeError:
                self._json_response({"error": "invalid JSON body"}, status=HTTPStatus.BAD_REQUEST)
            except ValueError as error:
                self._json_response({"error": str(error)}, status=HTTPStatus.BAD_REQUEST)
            except Exception as error:  # noqa: BLE001
                self._json_response({"error": f"internal error: {error}"}, status=HTTPStatus.INTERNAL_SERVER_ERROR)

        def do_PATCH(self) -> None:  # noqa: N802
            if not self._ensure_auth():
                return
            parsed = urlparse(self.path)
            task_id = _parse_task_id(parsed.path)
            if task_id is None:
                self._json_response({"error": "not found"}, status=HTTPStatus.NOT_FOUND)
                return
            try:
                payload = self._read_json()
                task = update_task(db_path, task_id, payload)
                if task is None:
                    self._json_response({"error": "task not found"}, status=HTTPStatus.NOT_FOUND)
                    return
                self._json_response({"ok": True, "task": task})
            except json.JSONDecodeError:
                self._json_response({"error": "invalid JSON body"}, status=HTTPStatus.BAD_REQUEST)
            except ValueError as error:
                self._json_response({"error": str(error)}, status=HTTPStatus.BAD_REQUEST)
            except Exception as error:  # noqa: BLE001
                self._json_response({"error": f"internal error: {error}"}, status=HTTPStatus.INTERNAL_SERVER_ERROR)

        def do_DELETE(self) -> None:  # noqa: N802
            if not self._ensure_auth():
                return
            parsed = urlparse(self.path)
            task_id = _parse_task_id(parsed.path)
            if task_id is None:
                self._json_response({"error": "not found"}, status=HTTPStatus.NOT_FOUND)
                return
            try:
                deleted = delete_task(db_path, task_id)
                if not deleted:
                    self._json_response({"error": "task not found"}, status=HTTPStatus.NOT_FOUND)
                    return
                self._json_response({"ok": True, "deleted_id": task_id})
            except Exception as error:  # noqa: BLE001
                self._json_response({"error": f"internal error: {error}"}, status=HTTPStatus.INTERNAL_SERVER_ERROR)

        def log_message(self, format: str, *args: object) -> None:
            return

    return TodoHandler


def run_todo_web(
    host: str = "127.0.0.1",
    port: int = 8787,
    db_path: Path | None = None,
    password: str | None = None,
) -> None:
    path = (db_path or Path("data/todo.db")).resolve()
    effective_password = password if password is not None else os.getenv("TODO_WEB_PASSWORD")
    init_db(path)
    handler_class = create_todo_handler(path, expected_password=effective_password)
    server = ThreadingHTTPServer((host, port), handler_class)
    print(f"[todo-web] {APP_TITLE} 실행: http://{host}:{port}")
    print(f"[todo-web] DB 파일: {path}")
    if effective_password:
        print("[todo-web] 인증: 활성화 (HTTP Basic)")
    else:
        print("[todo-web] 인증: 비활성화")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[todo-web] 서버 종료 중...")
    finally:
        server.server_close()
