from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, Iterable, List

CATEGORY_EXTENSIONS: Dict[str, set[str]] = {
    "images": {".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".bmp"},
    "documents": {".pdf", ".doc", ".docx", ".txt", ".md", ".rtf"},
    "code": {
        ".py",
        ".js",
        ".ts",
        ".tsx",
        ".jsx",
        ".java",
        ".c",
        ".cpp",
        ".h",
        ".go",
        ".rs",
        ".sh",
        ".html",
        ".css",
        ".json",
        ".yaml",
        ".yml",
        ".toml",
    },
    "archives": {".zip", ".tar", ".gz", ".bz2", ".7z", ".rar"},
}


@dataclass
class TidyResult:
    scanned_files: int
    moved_files: int
    actions: List[str]


@dataclass
class ReportData:
    generated_at: str
    source: str
    excludes: list[str]
    total_files: int
    total_dirs: int
    total_bytes: int
    top_extensions: list[tuple[str, int]]
    largest_files: list[tuple[str, int]]


def _category_for_extension(ext: str) -> str | None:
    lowered = ext.lower()
    for category, extensions in CATEGORY_EXTENSIONS.items():
        if lowered in extensions:
            return category
    return None


def tidy_directory(path: Path, rule: str, apply_changes: bool = False) -> TidyResult:
    if not path.exists() or not path.is_dir():
        raise ValueError(f"Path does not exist or is not a directory: {path}")

    actions: list[str] = []
    moved_files = 0
    scanned_files = 0

    for entry in sorted(path.iterdir()):
        if not entry.is_file():
            continue
        scanned_files += 1

        target_category = _category_for_extension(entry.suffix)
        if rule != "all":
            if target_category != rule:
                continue
        elif target_category is None:
            continue

        destination_dir = path / (target_category or rule)
        destination_path = destination_dir / entry.name

        if destination_path.exists():
            actions.append(f"SKIP {entry.name} -> {destination_dir.name} (already exists)")
            continue

        if apply_changes:
            destination_dir.mkdir(exist_ok=True)
            entry.rename(destination_path)
            moved_files += 1
            actions.append(f"MOVE {entry.name} -> {destination_dir.name}/")
        else:
            actions.append(f"PLAN {entry.name} -> {destination_dir.name}/")

    return TidyResult(scanned_files=scanned_files, moved_files=moved_files, actions=actions)


def _iter_files(source: Path) -> Iterable[Path]:
    for item in source.rglob("*"):
        if item.is_file():
            yield item


def _normalize_excludes(exclude: Iterable[str] | None) -> set[str]:
    if not exclude:
        return set()
    return {item.strip().strip("/") for item in exclude if item.strip()}


def _should_exclude_dir(rel_dir: str, name: str, excludes: set[str]) -> bool:
    return name in excludes or rel_dir in excludes


def collect_report_data(source: Path, exclude: Iterable[str] | None = None) -> ReportData:
    if not source.exists() or not source.is_dir():
        raise ValueError(f"Source does not exist or is not a directory: {source}")

    excludes = _normalize_excludes(exclude)
    files: list[Path] = []
    total_dirs = 0

    for root, dirs, filenames in os.walk(source, topdown=True):
        root_path = Path(root)
        kept_dirs: list[str] = []
        for name in dirs:
            rel_dir = (root_path / name).relative_to(source).as_posix()
            if _should_exclude_dir(rel_dir, name, excludes):
                continue
            kept_dirs.append(name)
        dirs[:] = kept_dirs
        total_dirs += len(dirs)
        for filename in filenames:
            file_path = root_path / filename
            if file_path.is_symlink():
                continue
            files.append(file_path)

    total_files = len(files)
    total_bytes = sum(file.stat().st_size for file in files)

    extension_counts: dict[str, int] = {}
    for file in files:
        ext = file.suffix.lower() or "[no extension]"
        extension_counts[ext] = extension_counts.get(ext, 0) + 1

    top_extensions = sorted(extension_counts.items(), key=lambda item: (-item[1], item[0]))[:10]
    largest_file_paths = sorted(files, key=lambda p: p.stat().st_size, reverse=True)[:5]
    largest_files = [
        (file.relative_to(source).as_posix(), file.stat().st_size) for file in largest_file_paths
    ]

    return ReportData(
        generated_at=datetime.now().isoformat(timespec="seconds"),
        source=str(source),
        excludes=sorted(excludes),
        total_files=total_files,
        total_dirs=total_dirs,
        total_bytes=total_bytes,
        top_extensions=top_extensions,
        largest_files=largest_files,
    )


def render_report_markdown(report: ReportData) -> str:
    excluded = ", ".join(report.excludes) if report.excludes else "none"

    lines = [
        "# Automation Report",
        "",
        f"Generated: {report.generated_at}",
        f"Source: `{report.source}`",
        f"- Excluded paths: {excluded}",
        "",
        "## Summary",
        "",
        f"- Total files: {report.total_files}",
        f"- Total directories: {report.total_dirs}",
        f"- Total size (bytes): {report.total_bytes}",
        "",
        "## Top Extensions",
        "",
    ]

    if report.top_extensions:
        lines.extend(f"- `{ext}`: {count}" for ext, count in report.top_extensions)
    else:
        lines.append("- No files found")

    lines.extend(["", "## Largest Files", ""])
    if report.largest_files:
        for rel, size in report.largest_files:
            lines.append(f"- `{rel}`: {size} bytes")
    else:
        lines.append("- No files found")

    return "\n".join(lines) + "\n"


def generate_report(source: Path, output: Path, exclude: Iterable[str] | None = None) -> str:
    report = collect_report_data(source, exclude=exclude)
    markdown = render_report_markdown(report)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(markdown, encoding="utf-8")
    return markdown
