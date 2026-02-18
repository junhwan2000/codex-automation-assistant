# codex-automation-assistant

Python-based personal automation assistant project.

## Quick Start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

## Commands

### 1) Greeting (legacy)

```bash
codex-assist --name j8428
```

### 2) Tidy files (dry-run)

```bash
codex-assist tidy --path ~/Downloads --rule images
```

Apply actual moves:

```bash
codex-assist tidy --path ~/Downloads --rule all --apply
```

### 3) Generate report

```bash
codex-assist report --from . --out docs/reports/current.md
```

### 4) Run web dashboard

```bash
codex-assist web --host 127.0.0.1 --port 8765
```

Then open `http://127.0.0.1:8765`.
The dashboard provides:
- `POST /api/tidy`: run tidy (dry-run or apply)
- `POST /api/report`: generate markdown report
- `GET /api/health`: health check

### 5) Run TODO website

```bash
codex-assist todo-web --host 127.0.0.1 --port 8787 --db data/todo.db
```

Then open `http://127.0.0.1:8787`.

Enable login (recommended for public access):

```bash
export TODO_WEB_PASSWORD='change-this-password'
codex-assist todo-web --host 0.0.0.0 --port 8787 --db data/todo.db
```

Or pass directly:

```bash
codex-assist todo-web --host 0.0.0.0 --port 8787 --db data/todo.db --password 'change-this-password'
```

TODO API:
- `GET /api/tasks`: list tasks (`category`, `status` query supported)
- `POST /api/tasks`: create task
- `PATCH /api/tasks/{id}`: update task
- `DELETE /api/tasks/{id}`: delete task
- `GET /api/health`: health check

Example task payload:

```json
{
  "title": "배포 점검",
  "description": "릴리즈 전 체크리스트 확인",
  "category": "work",
  "status": "todo",
  "priority": "high",
  "due_date": "2026-02-20"
}
```

## External Deployment

Docker image can be deployed on services like Render/Railway/Fly.io.

```bash
docker build -t codex-automation-assistant .
docker run --rm -p 8787:8787 codex-automation-assistant
```

Then access `http://localhost:8787`.
For managed deployment steps, see `docs/deployment.md`.

Render quick path:
1. Push repository to GitHub.
2. Create new Render Web Service from repo.
3. Runtime: Docker (`Dockerfile` auto-detected).
4. Add env var `TODO_WEB_PASSWORD`.
5. (Recommended) Mount persistent disk to `/app/data`.

## Structure

- `src/`: application source code
- `tests/`: automated tests
- `docs/`: documentation and notes

## Context Engineering Setup

Use the templates in `docs/context-engineering/` to give Codex precise context.

Recommended flow:
1. Fill `docs/context-engineering/PROJECT_CONTEXT.md` once.
2. Copy `docs/context-engineering/TASK_BRIEF_TEMPLATE.md` for each task.
3. Track choices in `docs/context-engineering/DECISION_LOG.md`.
4. End sessions with `docs/context-engineering/HANDOFF_TEMPLATE.md`.
