# ── Stage 1: frontend-builder ──────────────────────────────────────────────
FROM node:20-alpine AS frontend-builder

WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --prefer-offline

COPY frontend/ ./
RUN npm run build
# Output en /microsite_static (outDir: '../microsite_static' en vite.config.ts)


# ── Stage 2: python-builder ────────────────────────────────────────────────
FROM python:3.11-slim-bookworm AS python-builder

WORKDIR /app
COPY requirements.lock .
COPY pyproject.toml .
COPY src/ src/

RUN pip install --no-cache-dir -r requirements.lock && \
    pip install --no-cache-dir --no-deps .


# ── Stage 3: runtime ───────────────────────────────────────────────────────
FROM python:3.11-slim-bookworm

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && \
    apt-get install -y --no-install-recommends wkhtmltopdf && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY --from=python-builder /usr/local/lib/python3.11/site-packages \
                            /usr/local/lib/python3.11/site-packages
COPY --from=python-builder /usr/local/bin/uvicorn /usr/local/bin/uvicorn

COPY src/ src/
COPY config.yaml .
COPY contexts/ contexts/

COPY --from=frontend-builder /microsite_static /app/microsite_static

EXPOSE 8005

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request,ssl; urllib.request.urlopen('https://localhost:8005/health', context=ssl._create_unverified_context())" || exit 1

CMD ["uvicorn", "unq_cert_issuer.main:app", \
     "--host", "0.0.0.0", "--port", "8005", \
     "--ssl-keyfile", "/certs/key.pem", \
     "--ssl-certfile", "/certs/cert.pem"]
