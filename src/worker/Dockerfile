FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 MEDIA_DIR=/data/media

WORKDIR /srv/worker
COPY pyproject.toml ./
COPY worker ./worker
RUN pip install . \
 && useradd --uid 10001 --no-create-home app \
 && mkdir -p /data/media && chown app:app /data/media

USER app
CMD ["python", "-m", "worker.main"]
