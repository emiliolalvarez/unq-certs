# ── Stage 1: python-builder ────────────────────────────────────────────────
FROM python:3.11-slim-bookworm AS python-builder

WORKDIR /app
COPY pyproject.toml .
COPY src src/

RUN pip install --no-cache-dir --no-deps .


# ── Stage 2: runtime ───────────────────────────────────────────────────────
FROM python:3.11-slim-bookworm

WORKDIR /app

COPY --from=python-builder /usr/local/lib/python3.11/site-packages \
                            /usr/local/lib/python3.11/site-packages
COPY --from=python-builder /usr/local/bin/uvicorn /usr/local/bin/uvicorn

COPY src src/

EXPOSE 8011

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8011/health')" || exit 1

CMD ["uvicorn", "unq_cert_email.main:app", \
     "--host", "0.0.0.0", "--port", "8011"]
