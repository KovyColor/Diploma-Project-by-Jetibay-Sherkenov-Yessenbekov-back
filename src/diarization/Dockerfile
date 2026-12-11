# Local diarization service (pyannote.audio 4.x). Heavy image: torch + ffmpeg.
# Built only with `docker compose --profile ai` (or --profile models).
FROM python:3.12-slim

# CPU wheels by default; for an NVIDIA GPU build with
#   --build-arg TORCH_INDEX=https://download.pytorch.org/whl/cu128
ARG TORCH_INDEX=https://download.pytorch.org/whl/cpu

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 \
    MEDIA_DIR=/data/media HF_HOME=/models/hf PYANNOTE_METRICS_ENABLED=false

RUN apt-get update \
 && apt-get install -y --no-install-recommends ffmpeg \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /srv/diarization
COPY pyproject.toml ./
COPY diarization ./diarization
RUN pip install --extra-index-url "$TORCH_INDEX" ".[model]" \
 && useradd --uid 10001 --no-create-home app \
 && mkdir -p /models/hf && chown app:app /models/hf

USER app
EXPOSE 8091
HEALTHCHECK --interval=10s --timeout=3s --retries=30 --start-period=60s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8091/healthz', timeout=2)"
CMD ["uvicorn", "diarization.app:app", "--host", "0.0.0.0", "--port", "8091"]
