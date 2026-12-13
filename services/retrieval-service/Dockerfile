
# syntax=docker/dockerfile:1.7

FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app
ENV PIP_DEFAULT_TIMEOUT=600
ENV PIP_RETRIES=20

COPY requirements.txt .

# Install dependencies with persistent BuildKit pip cache
RUN --mount=type=cache,target=/root/.cache/pip \
    python -m pip install \
    --index-url https://pypi.org/simple \
    --timeout=600 \
    --retries=20 \
    --progress-bar off \
    -r requirements.txt

COPY app/ ./app/

RUN useradd --create-home appuser \
    && chown -R appuser:appuser /app

USER appuser

EXPOSE 8006

HEALTHCHECK --interval=30s \
    --timeout=5s \
    --start-period=20s \
    --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8006/ready', timeout=5)" || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8006"]
