from pathlib import Path

from codex_automation_assistant import __version__
from codex_automation_assistant.automation import (
    collect_report_data,
    generate_report,
    render_report_markdown,
    tidy_directory,
)


def test_version() -> None:
    assert __version__ == "0.1.0"


def test_tidy_directory_apply_images(tmp_path: Path) -> None:
    image = tmp_path / "photo.jpg"
    doc = tmp_path / "notes.txt"
    image.write_text("img", encoding="utf-8")
    doc.write_text("doc", encoding="utf-8")

    result = tidy_directory(tmp_path, rule="images", apply_changes=True)

    assert result.scanned_files == 2
    assert result.moved_files == 1
    assert (tmp_path / "images" / "photo.jpg").exists()
    assert (tmp_path / "notes.txt").exists()


def test_generate_report_writes_markdown(tmp_path: Path) -> None:
    source = tmp_path / "workspace"
    source.mkdir()
    (source / "a.py").write_text("print('hi')", encoding="utf-8")
    (source / "notes.txt").write_text("hello", encoding="utf-8")

    out = tmp_path / "docs" / "report.md"
    markdown = generate_report(source, out)

    assert out.exists()
    assert "# Automation Report" in markdown
    assert "Total files: 2" in markdown
    assert "`a.py`" in markdown or "`.py`" in markdown


def test_collect_report_data_excludes_directory(tmp_path: Path) -> None:
    source = tmp_path / "workspace"
    source.mkdir()
    keep = source / "keep"
    skip = source / "skipme"
    keep.mkdir()
    skip.mkdir()
    (keep / "a.py").write_text("print('ok')", encoding="utf-8")
    (skip / "b.py").write_text("print('skip')", encoding="utf-8")

    report = collect_report_data(source, exclude=["skipme"])

    assert report.total_files == 1
    assert report.excludes == ["skipme"]
    assert report.largest_files[0][0] == "keep/a.py"


def test_render_report_markdown_uses_structured_data(tmp_path: Path) -> None:
    source = tmp_path / "workspace"
    source.mkdir()
    (source / "a.md").write_text("hello", encoding="utf-8")

    report = collect_report_data(source)
    markdown = render_report_markdown(report)

    assert "Excluded paths: none" in markdown
    assert "Total files: 1" in markdown
