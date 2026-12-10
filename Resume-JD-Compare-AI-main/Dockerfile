FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_SYSTEM_PYTHON=1 \
    OMP_NUM_THREADS=1 \
    MALLOC_ARENA_MAX=2 \
    FASTEMBED_CACHE_PATH=/app/.fastembed_cache \
    HF_HOME=/app/.hf_cache

WORKDIR /app

RUN pip install --no-cache-dir uv

COPY pyproject.toml uv.lock README.md ./
COPY src ./src
COPY app ./app

RUN uv pip install --system --no-cache -r pyproject.toml && \
    mkdir -p /app/.fastembed_cache /app/.hf_cache && \
    python -c "from app.rag.embeddings import get_embedding_model; get_embedding_model()"

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.getenv(\"PORT\", \"8000\")}/health')" || exit 1

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1"]
