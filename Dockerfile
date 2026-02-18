FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY pyproject.toml README.md ./
COPY src ./src

RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -e .

EXPOSE 8787

CMD ["python", "-m", "codex_automation_assistant.cli", "todo-web", "--host", "0.0.0.0", "--port", "8787", "--db", "/app/data/todo.db"]
