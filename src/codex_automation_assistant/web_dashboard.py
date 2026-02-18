from __future__ import annotations

import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from codex_automation_assistant.automation import (
    CATEGORY_EXTENSIONS,
    collect_report_data,
    generate_report,
    tidy_directory,
)

APP_TITLE = "코덱스 자동화 대시보드"

HTML_PAGE = """<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>코덱스 자동화 대시보드</title>
  <style>
    :root {
      --bg-1: #0f172a;
      --bg-2: #1f2937;
      --card: rgba(15, 23, 42, 0.72);
      --line: rgba(255, 255, 255, 0.18);
      --text: #e5e7eb;
      --muted: #93a4b7;
      --accent: #22d3ee;
      --accent-2: #f59e0b;
      --good: #34d399;
      --warn: #f97316;
      --mono: "IBM Plex Mono", "SFMono-Regular", Menlo, monospace;
      --sans: "Space Grotesk", "Segoe UI", sans-serif;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      min-height: 100vh;
      font-family: var(--sans);
      color: var(--text);
      background:
        radial-gradient(circle at 0% 0%, rgba(34, 211, 238, 0.35), transparent 45%),
        radial-gradient(circle at 100% 100%, rgba(245, 158, 11, 0.3), transparent 40%),
        linear-gradient(135deg, var(--bg-1), var(--bg-2));
      display: grid;
      place-items: center;
      padding: 24px;
    }
    .layout {
      width: min(1100px, 100%);
      display: grid;
      gap: 16px;
      grid-template-columns: repeat(12, 1fr);
    }
    .hero, .panel, .output {
      border: 1px solid var(--line);
      background: var(--card);
      backdrop-filter: blur(4px);
      border-radius: 16px;
      padding: 18px;
      box-shadow: 0 10px 24px rgba(0,0,0,.2);
    }
    .hero { grid-column: 1 / -1; }
    .panel { grid-column: span 6; }
    .output { grid-column: 1 / -1; }
    @media (max-width: 900px) {
      .panel { grid-column: 1 / -1; }
    }
    h1, h2 { margin: 0 0 12px; }
    h1 { font-size: clamp(1.4rem, 2vw + 1rem, 2rem); }
    h2 { font-size: 1.1rem; }
    .subtitle { margin: 0; color: var(--muted); }
    .stack { display: grid; gap: 10px; }
    label { font-size: .85rem; color: var(--muted); }
    input, select {
      width: 100%;
      margin-top: 4px;
      padding: 10px 12px;
      border-radius: 10px;
      border: 1px solid var(--line);
      background: rgba(2, 6, 23, 0.65);
      color: var(--text);
      font-family: var(--mono);
    }
    .row {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 10px;
    }
    @media (max-width: 650px) {
      .row { grid-template-columns: 1fr; }
    }
    .checkline {
      display: flex;
      align-items: center;
      gap: 8px;
      color: var(--muted);
      font-size: .9rem;
    }
    .checkline input { width: auto; margin: 0; }
    button {
      padding: 11px 14px;
      border: none;
      border-radius: 10px;
      background: linear-gradient(120deg, var(--accent), var(--accent-2));
      color: #0b1220;
      font-weight: 700;
      cursor: pointer;
    }
    button:hover { filter: brightness(1.05); }
    pre {
      margin: 0;
      padding: 14px;
      border-radius: 12px;
      border: 1px solid var(--line);
      background: rgba(2, 6, 23, 0.7);
      color: #d1fae5;
      overflow: auto;
      min-height: 280px;
      font-family: var(--mono);
      font-size: .85rem;
      line-height: 1.35;
    }
    .status {
      margin-top: 8px;
      font-size: .85rem;
      color: var(--muted);
    }
    .hint { color: var(--muted); font-size: .85rem; margin-top: 2px; }
    .ok { color: var(--good); }
    .err { color: var(--warn); }
  </style>
</head>
<body>
  <main class="layout">
    <section class="hero">
      <h1>코덱스 자동화 대시보드</h1>
      <p class="subtitle"><code>tidy</code>와 <code>report</code>를 웹에서 실행하면서 기존 CLI 흐름을 그대로 유지할 수 있습니다.</p>
    </section>

    <section class="panel">
      <h2>파일 정리 실행</h2>
      <form id="tidy-form" class="stack">
        <label>폴더 경로
          <input id="tidy-path" value="/home/j8428/projects/codex-automation-assistant" required />
        </label>
        <div class="row">
          <label>규칙
            <select id="tidy-rule">
              <option value="all">전체 (all)</option>
              <option value="images">이미지 (images)</option>
              <option value="documents">문서 (documents)</option>
              <option value="code">코드 (code)</option>
              <option value="archives">압축파일 (archives)</option>
            </select>
          </label>
          <label class="checkline">실제 이동 적용
            <input id="tidy-apply" type="checkbox" />
          </label>
        </div>
        <button type="submit">정리 실행</button>
        <div class="hint">체크 해제 시 실제 변경 없이 계획만 확인합니다.</div>
      </form>
      <div id="tidy-status" class="status"></div>
    </section>

    <section class="panel">
      <h2>리포트 생성</h2>
      <form id="report-form" class="stack">
        <label>분석 대상 폴더
          <input id="report-source" value="/home/j8428" required />
        </label>
        <label>출력 마크다운 파일
          <input id="report-out" value="docs/reports/dashboard-report.md" required />
        </label>
        <label>제외 경로 (쉼표 구분)
          <input id="report-exclude" value=".nvm,.cache" />
        </label>
        <button type="submit">리포트 만들기</button>
      </form>
      <div id="report-status" class="status"></div>
    </section>

    <section class="output">
      <h2>실행 결과</h2>
      <pre id="result">작업 대기 중...</pre>
    </section>
  </main>
  <script>
    const resultEl = document.getElementById("result");
    const tidyStatusEl = document.getElementById("tidy-status");
    const reportStatusEl = document.getElementById("report-status");

    function showResult(data) {
      resultEl.textContent = JSON.stringify(data, null, 2);
    }

    async function postJson(url, payload) {
      const response = await fetch(url, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const body = await response.json();
      if (!response.ok) {
        throw new Error(body.error || "요청에 실패했습니다.");
      }
      return body;
    }

    document.getElementById("tidy-form").addEventListener("submit", async (event) => {
      event.preventDefault();
      tidyStatusEl.textContent = "파일 정리 실행 중...";
      tidyStatusEl.className = "status";
      try {
        const data = await postJson("/api/tidy", {
          path: document.getElementById("tidy-path").value.trim(),
          rule: document.getElementById("tidy-rule").value,
          apply: document.getElementById("tidy-apply").checked,
        });
        tidyStatusEl.textContent = "파일 정리가 완료되었습니다.";
        tidyStatusEl.className = "status ok";
        showResult(data);
      } catch (error) {
        tidyStatusEl.textContent = error.message;
        tidyStatusEl.className = "status err";
      }
    });

    document.getElementById("report-form").addEventListener("submit", async (event) => {
      event.preventDefault();
      reportStatusEl.textContent = "리포트 생성 중...";
      reportStatusEl.className = "status";
      const excludes = document
        .getElementById("report-exclude")
        .value.split(",")
        .map((item) => item.trim())
        .filter(Boolean);
      try {
        const data = await postJson("/api/report", {
          source: document.getElementById("report-source").value.trim(),
          out: document.getElementById("report-out").value.trim(),
          exclude: excludes,
        });
        reportStatusEl.textContent = "리포트가 생성되었습니다.";
        reportStatusEl.className = "status ok";
        showResult(data);
      } catch (error) {
        reportStatusEl.textContent = error.message;
        reportStatusEl.className = "status err";
      }
    });
  </script>
</body>
</html>
"""


def _safe_bool(value: object) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        lowered = value.strip().lower()
        return lowered in {"1", "true", "yes", "on"}
    return False


def _parse_exclude(value: object) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str):
        return [item.strip() for item in value.split(",") if item.strip()]
    raise ValueError("exclude must be a list or comma-separated string")


def create_dashboard_handler(workspace_root: Path) -> type[BaseHTTPRequestHandler]:
    allowed_rules = set(CATEGORY_EXTENSIONS.keys()) | {"all"}

    class DashboardHandler(BaseHTTPRequestHandler):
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
            if not raw:
                return {}
            return json.loads(raw.decode("utf-8"))

        def _resolve_path(self, raw_path: str) -> Path:
            candidate = Path(raw_path).expanduser()
            if candidate.is_absolute():
                return candidate.resolve()
            return (workspace_root / candidate).resolve()

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path == "/":
                self._html_response(HTML_PAGE)
                return
            if parsed.path == "/api/health":
                self._json_response({"status": "ok", "app": APP_TITLE})
                return
            self._json_response({"error": "Not found"}, status=HTTPStatus.NOT_FOUND)

        def do_POST(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            try:
                payload = self._read_json()
                if parsed.path == "/api/tidy":
                    raw_path = str(payload.get("path", "")).strip()
                    rule = str(payload.get("rule", "all")).strip()
                    apply_changes = _safe_bool(payload.get("apply", False))
                    if not raw_path:
                        raise ValueError("path is required")
                    if rule not in allowed_rules:
                        raise ValueError(f"rule must be one of: {', '.join(sorted(allowed_rules))}")
                    target_path = self._resolve_path(raw_path)
                    result = tidy_directory(target_path, rule=rule, apply_changes=apply_changes)
                    self._json_response(
                        {
                            "ok": True,
                            "mode": "APPLY" if apply_changes else "DRY-RUN",
                            "path": str(target_path),
                            "rule": rule,
                            "scanned_files": result.scanned_files,
                            "moved_files": result.moved_files,
                            "actions": result.actions,
                        }
                    )
                    return

                if parsed.path == "/api/report":
                    raw_source = str(payload.get("source", "")).strip()
                    raw_out = str(payload.get("out", "")).strip()
                    if not raw_source:
                        raise ValueError("source is required")
                    source = self._resolve_path(raw_source)
                    output = self._resolve_path(raw_out) if raw_out else workspace_root / "docs/reports/dashboard-report.md"
                    exclude = _parse_exclude(payload.get("exclude"))
                    report_data = collect_report_data(source, exclude=exclude)
                    markdown = generate_report(source, output, exclude=exclude)
                    self._json_response(
                        {
                            "ok": True,
                            "source": str(source),
                            "output": str(output),
                            "summary": {
                                "total_files": report_data.total_files,
                                "total_directories": report_data.total_dirs,
                                "total_bytes": report_data.total_bytes,
                                "top_extensions": report_data.top_extensions,
                                "largest_files": report_data.largest_files,
                                "excluded_paths": report_data.excludes,
                            },
                            "preview": markdown.splitlines()[:40],
                        }
                    )
                    return

                self._json_response({"error": "Not found"}, status=HTTPStatus.NOT_FOUND)
            except json.JSONDecodeError:
                self._json_response({"error": "invalid JSON body"}, status=HTTPStatus.BAD_REQUEST)
            except ValueError as error:
                self._json_response({"error": str(error)}, status=HTTPStatus.BAD_REQUEST)
            except Exception as error:  # noqa: BLE001
                self._json_response({"error": f"internal error: {error}"}, status=HTTPStatus.INTERNAL_SERVER_ERROR)

        def log_message(self, format: str, *args: object) -> None:
            return

    return DashboardHandler


def run_dashboard(host: str = "127.0.0.1", port: int = 8765, workspace_root: Path | None = None) -> None:
    root = workspace_root.resolve() if workspace_root else Path.cwd().resolve()
    handler_class = create_dashboard_handler(root)
    server = ThreadingHTTPServer((host, port), handler_class)
    print(f"[web] {APP_TITLE} running at http://{host}:{port}")
    print(f"[web] workspace root: {root}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[web] stopping server...")
    finally:
        server.server_close()
