# Project Context (Single Source)

## 1) Goal

- Build a practical Python CLI assistant for personal automation.
- Keep commands simple, scriptable, and testable.

## 2) Current capabilities

- `tidy`: organize files by category.
- `report`: generate markdown report for a directory with optional excludes.

## 3) Scope boundaries

- In scope: local filesystem automation, CLI UX, report generation.
- Out of scope: cloud backend, GUI app, multi-user auth.

## 4) Technical baseline

- Python package with `pyproject.toml`.
- Source path: `src/codex_automation_assistant/`.
- Tests path: `tests/`.

## 5) Engineering rules

- Preserve backward compatibility unless explicitly approved.
- Add or update tests for behavior changes.
- Keep interfaces minimal and explicit.
- Prefer deterministic behavior over implicit magic.

## 6) Quality gate

- Command examples in README stay accurate.
- New logic has edge-case handling and clear errors.
- No unrelated file churn in commits.
