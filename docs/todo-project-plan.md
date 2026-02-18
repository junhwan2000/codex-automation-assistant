# TODO Website Project Plan

## Goal

Build a simple web app to track:
- tasks to do with Codex
- real work tasks

## MVP Scope

1. Create/read/update/delete tasks
2. Category: `codex`, `work`
3. Status: `todo`, `doing`, `done`
4. Priority: `high`, `medium`, `low`
5. Filter by category/status
6. Persist data in SQLite

## Implementation Phases

### Phase 1 (Done)
- SQLite task store (`todo_store.py`)
- HTTP server + UI (`todo_web.py`)
- CLI command: `codex-assist todo-web`
- Deployment files: `Dockerfile`, `.dockerignore`, `docs/deployment.md`

### Phase 2 (Next)
- Inline edit (title/description/due date)
- Search box
- Pagination for large task lists

### Phase 3 (Next)
- Authentication for public deployment
- Team/shared mode with user ownership
- Activity log and export

## Success Criteria

- Can open UI in browser and manage tasks
- Data survives app restart with persistent DB path
- Can deploy externally with Docker-based hosting
