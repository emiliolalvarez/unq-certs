FROM python:3.11-slim-bookworm AS builder

WORKDIR /app
COPY pyproject.toml .
COPY src/ src/

RUN pip install --no-cache-dir .

FROM python:3.11-slim-bookworm

WORKDIR /app

COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /usr/local/bin/uvicorn /usr/local/bin/uvicorn
COPY src/ src/
COPY templates/ templates/
COPY contexts/ contexts/

EXPOSE 8006

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request,ssl; urllib.request.urlopen('https://localhost:8006/health', context=ssl._create_unverified_context())" || exit 1

CMD ["uvicorn", "unq_cert_verifier.main:app", "--host", "0.0.0.0", "--port", "8006", "--ssl-keyfile", "/certs/key.pem", "--ssl-certfile", "/certs/cert.pem"]
