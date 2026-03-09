# ── Build stage ───────────────────────────────────────────────────────────────
FROM python:3.12-slim AS builder

WORKDIR /app

# Install dependencies into an isolated prefix so the final image stays lean
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# ── Runtime stage ─────────────────────────────────────────────────────────────
FROM python:3.12-slim

LABEL maintainer="prompt-router"
LABEL description="LLM Prompt Router — powered by Ollama (local, free)"

WORKDIR /app

COPY --from=builder /install /usr/local
COPY prompts.py router.py main.py ./

VOLUME ["/app/logs"]


ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    LOG_FILE=/app/logs/route_log.jsonl
ENTRYPOINT ["python", "main.py"]
