# One container, one process: the FastAPI app serving the page and the API.
# Built for a Hugging Face Docker Space (listens on 7860, runs as uid 1000).
FROM python:3.11-slim

COPY --from=ghcr.io/astral-sh/uv:0.10.2 /uv /bin/uv

RUN useradd -m -u 1000 user
USER user
WORKDIR /home/user/app

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PATH="/home/user/app/.venv/bin:$PATH" \
    HISTORY_DB=/tmp/speakup.db \
    PORT=7860

COPY --chown=user pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-dev --no-install-project

COPY --chown=user app ./app

EXPOSE 7860
HEALTHCHECK CMD python -c "import urllib.request,os; urllib.request.urlopen(f'http://localhost:{os.environ[\"PORT\"]}/api/health')"
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT} --proxy-headers --forwarded-allow-ips='*'"]
