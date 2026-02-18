from __future__ import annotations

import argparse
from pathlib import Path

from codex_automation_assistant.automation import generate_report, tidy_directory
from codex_automation_assistant.todo_web import run_todo_web
from codex_automation_assistant.web_dashboard import run_dashboard


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="codex-assist",
        description="CLI for Codex Automation Assistant",
    )
    parser.add_argument("--name", default="world", help="Name to greet (legacy mode)")

    subparsers = parser.add_subparsers(dest="command")

    tidy_parser = subparsers.add_parser("tidy", help="Organize files in a directory")
    tidy_parser.add_argument("--path", required=True, help="Target directory path")
    tidy_parser.add_argument(
        "--rule",
        choices=["images", "documents", "code", "archives", "all"],
        default="all",
        help="Which category to organize",
    )
    tidy_parser.add_argument(
        "--apply",
        action="store_true",
        help="Apply changes (default is dry-run plan)",
    )

    report_parser = subparsers.add_parser("report", help="Generate a markdown directory report")
    report_parser.add_argument("--from", dest="source", required=True, help="Source directory")
    report_parser.add_argument("--out", required=True, help="Output markdown file path")
    report_parser.add_argument(
        "--exclude",
        action="append",
        default=[],
        help="Exclude a directory by name or relative path (repeatable)",
    )

    web_parser = subparsers.add_parser("web", help="Run local web dashboard")
    web_parser.add_argument("--host", default="127.0.0.1", help="Host to bind")
    web_parser.add_argument("--port", type=int, default=8765, help="Port to bind")

    todo_parser = subparsers.add_parser("todo-web", help="Run TODO board website")
    todo_parser.add_argument("--host", default="127.0.0.1", help="Host to bind")
    todo_parser.add_argument("--port", type=int, default=8787, help="Port to bind")
    todo_parser.add_argument(
        "--db",
        default="data/todo.db",
        help="SQLite DB file path (default: data/todo.db)",
    )
    todo_parser.add_argument(
        "--password",
        default=None,
        help="Basic auth password (or use TODO_WEB_PASSWORD env var)",
    )

    return parser


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "tidy":
        result = tidy_directory(Path(args.path), rule=args.rule, apply_changes=args.apply)
        mode = "APPLY" if args.apply else "DRY-RUN"
        print(f"[tidy] mode={mode} scanned={result.scanned_files} moved={result.moved_files}")
        for action in result.actions:
            print(action)
        return

    if args.command == "report":
        generate_report(Path(args.source), Path(args.out), exclude=args.exclude)
        print(f"[report] generated: {args.out}")
        return

    if args.command == "web":
        run_dashboard(host=args.host, port=args.port, workspace_root=Path.cwd())
        return

    if args.command == "todo-web":
        run_todo_web(host=args.host, port=args.port, db_path=Path(args.db), password=args.password)
        return

    print(f"Hello, {args.name}!")


if __name__ == "__main__":
    main()
