
FROM python:3.11-slim

# Python runtime configuration
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PIP_DEFAULT_TIMEOUT=120
ENV PIP_RETRIES=10

# Application directory
WORKDIR /app

# Install dependencies
COPY requirements.txt .

RUN pip install \
    --no-cache-dir \
    --default-timeout=120 \
    --retries=10 \
    -r requirements.txt

# Copy application source
COPY app/ ./app/

# Create non-root application user
RUN useradd --create-home appuser \
    && chown -R appuser:appuser /app

USER appuser

# Gateway port
EXPOSE 8008

# Container health check
HEALTHCHECK --interval=30s \
    --timeout=5s \
    --start-period=20s \
    --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8008/ready', timeout=10)" || exit 1

# Start FastAPI
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8008"]
