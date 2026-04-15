FROM python:3.11-slim-bookworm AS builder

WORKDIR /app
COPY pyproject.toml .
COPY src/ src/

# merkletools declares pysha3 as dependency but only imports it on Python < 3.6
# On 3.11+ it uses hashlib natively. Install merkletools --no-deps to skip pysha3.
RUN pip install --no-cache-dir --no-deps merkletools && \
    pip install --no-cache-dir .

FROM python:3.11-slim-bookworm

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && \
    apt-get install -y --no-install-recommends wkhtmltopdf && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /usr/local/bin/uvicorn /usr/local/bin/uvicorn
COPY src/ src/
COPY config.yaml .
COPY contexts/ contexts/

EXPOSE 8005

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8005/health')" || exit 1

CMD ["uvicorn", "unq_cert_issuer.main:app", "--host", "0.0.0.0", "--port", "8005"]
