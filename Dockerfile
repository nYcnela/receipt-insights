FROM python:3.13-slim-bookworm

WORKDIR /app

RUN pip install --no-cache-dir "uv==0.10.7"

# Install locked runtime dependencies before copying the source so dependency
# downloads remain cached between application-only rebuilds.
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project

COPY app ./app

ENV PATH="/app/.venv/bin:${PATH}" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
