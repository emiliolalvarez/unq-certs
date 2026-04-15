FROM python:3.11-slim-bookworm AS builder

WORKDIR /app
COPY pyproject.toml .
COPY src/ src/

# merkletools depends on pysha3 which is broken on Python 3.11+
# safe-pysha3 is a compatible fork with pre-built wheels
# Install it first, then force pip to skip pysha3 resolution
RUN pip install --no-cache-dir safe-pysha3 && \
    pip install --no-cache-dir --no-deps merkletools && \
    pip install --no-cache-dir --no-deps . && \
    pip install --no-cache-dir \
        fastapi uvicorn[standard] pydantic pydantic-settings pyyaml \
        web3 pyld cbor2 base58 "qrcode[pil]"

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
