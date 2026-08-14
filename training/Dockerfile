FROM python:3.11-slim AS base

# Mirrors the repo's own directory layout under /app so
# training/src/training/dataset.py's repo-root-relative path resolution
# (parents[3]) works identically to running it on the host.
WORKDIR /app

COPY training/requirements.txt training/requirements.txt
RUN pip install --no-cache-dir -r training/requirements.txt

COPY services/signal-twin/src/ services/signal-twin/src/
COPY services/feature-service/src/ services/feature-service/src/
COPY training/src/ training/src/

ENV PYTHONPATH=/app/training/src
ENV PYTHONUNBUFFERED=1

WORKDIR /app
CMD ["python", "-m", "training.train"]
