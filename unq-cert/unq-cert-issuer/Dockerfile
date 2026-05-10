# ── Stage 1: python-builder ────────────────────────────────────────────────
FROM python:3.11-slim-bookworm AS python-builder

WORKDIR /app
COPY requirements.lock .
COPY pyproject.toml .
COPY src/ src/

RUN pip install --no-cache-dir -r requirements.lock && \
    pip install --no-cache-dir --no-deps .


# ── Stage 2: runtime ───────────────────────────────────────────────────────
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

EXPOSE 8005

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request,ssl; urllib.request.urlopen('https://localhost:8005/health', context=ssl._create_unverified_context())" || exit 1

CMD ["uvicorn", "unq_cert_issuer.main:app", \
     "--host", "0.0.0.0", "--port", "8005", \
     "--ssl-keyfile", "/certs/key.pem", \
     "--ssl-certfile", "/certs/cert.pem"]
