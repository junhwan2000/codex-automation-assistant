# Context Engineering Kit

This folder helps you talk to Codex with stable, high-signal context.

## How to use

1. Write fixed project facts in `PROJECT_CONTEXT.md`.
2. For each request, copy `TASK_BRIEF_TEMPLATE.md` and fill it.
3. Record key decisions in `DECISION_LOG.md`.
4. When ending a session, hand off with `HANDOFF_TEMPLATE.md`.

## Quick send format

Paste this at the top of your message to Codex:

```md
[Context]
- Project: codex-automation-assistant
- Current branch: <branch>
- Relevant files: <file paths>

[Task]
<what you want implemented>

[Constraints]
- Keep existing behavior unless stated
- Add tests for changed behavior
- No unrelated refactors

[Definition of Done]
- <clear success criteria>

[Output]
- Summary
- Changed files
- Verification results
```
