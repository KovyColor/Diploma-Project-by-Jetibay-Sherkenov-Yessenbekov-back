# Build context: src/ (the API needs src/db/migrations).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 \
    MIGRATIONS_DIR=/srv/db/migrations MEDIA_DIR=/data/media

WORKDIR /srv/api
COPY api/pyproject.toml ./
COPY api/app ./app
RUN pip install . \
 && useradd --uid 10001 --no-create-home app \
 && mkdir -p /data/media && chown app:app /data/media
COPY db/migrations /srv/db/migrations

USER app
EXPOSE 8000
HEALTHCHECK --interval=5s --timeout=3s --retries=20 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/readyz', timeout=2)"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
