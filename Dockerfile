# One image for api, worker and seeder: they share code, so they share a build.
FROM python:3.11-slim AS runtime

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/models \
    PYTHONPATH=/app/backend:/app

RUN apt-get update && apt-get install -y --no-install-recommends \
        tesseract-ocr \
        tesseract-ocr-eng \
        libglib2.0-0 \
        libgl1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY backend/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

# Dev extras (pytest) sit in their own layer so `make test` needs no extra step
# without invalidating the expensive dependency install above.
COPY backend/requirements-dev.txt /app/requirements-dev.txt
RUN pip install --no-cache-dir -r /app/requirements-dev.txt

# Bake the embedding model in so the first query does not need the network.
# This sits above the source COPY on purpose: the download is slow and never
# changes, so code edits must not invalidate it.
RUN python -c "from sentence_transformers import SentenceTransformer; \
SentenceTransformer('BAAI/bge-small-en-v1.5', cache_folder='/models')" \
    || echo "embedding model will be downloaded on first use"

COPY backend/ /app/backend
COPY seed/ /app/seed
COPY eval/ /app/eval
COPY worker/ /app/worker

WORKDIR /app/backend

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
