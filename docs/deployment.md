# TODO Website Deployment Guide

This project includes a Docker image for external deployment.

## 1) Local container test

```bash
docker build -t codex-automation-assistant .
docker run --rm -p 8787:8787 codex-automation-assistant
```

Open `http://localhost:8787`.

## 2) Render deployment (recommended)

1. Push this repository to GitHub.
2. In Render, create a new **Web Service** from the repo.
3. Use Docker runtime (Render auto-detects `Dockerfile`).
4. Set service port to `8787`.
5. Add environment variable:
   - `TODO_WEB_PASSWORD=<strong-password>`
6. Deploy.

Optional persistent storage:
- Add a disk mount and map it to `/app/data` so SQLite data survives redeploys.

If using Blueprint deploy, `render.yaml` is included in this repo.

## 3) Railway/Fly.io

- Both can deploy directly from `Dockerfile`.
- Expose/route port `8787`.
- Use persistent volume for `/app/data` if you need durable task data.

## 4) Security baseline for public deployment

- Put behind HTTPS (managed by platform).
- Enable `TODO_WEB_PASSWORD` (HTTP Basic auth).
- Restrict admin endpoints if added later.
