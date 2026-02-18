# Task Brief Template

Copy and fill this template when asking Codex to implement work.

```md
[Intent]
- Goal:
- Why now:

[Current State]
- Relevant files:
- Current behavior:
- Known issues:

[Requested Change]
- Functional changes:
- Non-functional changes:

[Constraints]
- Must keep:
- Must avoid:
- Allowed tools/commands:

[Acceptance Criteria]
1.
2.
3.

[Verification]
- Tests to run:
- Manual checks:

[Output Format]
- Show: summary, changed files, verification results
```

## Good example

```md
[Intent]
- Goal: Add `--format json` to `report`
- Why now: I need machine-readable output for downstream scripts

[Current State]
- Relevant files: src/codex_automation_assistant/cli.py, src/codex_automation_assistant/automation.py
- Current behavior: report only writes markdown

[Requested Change]
- Functional changes: add json output option
- Non-functional changes: keep existing markdown default behavior

[Constraints]
- Must keep: current markdown output unchanged
- Must avoid: breaking CLI flags used in README

[Acceptance Criteria]
1. `report` supports `--format markdown|json`
2. Existing markdown behavior remains default
3. Tests cover both formats
```
