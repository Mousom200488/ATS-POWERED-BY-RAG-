
# Python 3.11 base image
FROM python:3.11-slim

# Application working directory
WORKDIR /app

# Python environment settings
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app
ENV PIP_DEFAULT_TIMEOUT=600
ENV PIP_RETRIES=10

# Install Python dependencies
COPY requirements.txt .

RUN python -m pip install \
    --no-cache-dir \
    --index-url https://pypi.org/simple \
    --timeout=600 \
    --retries=10 \
    -r requirements.txt

# Copy application source code
COPY app/ ./app/

# Create non-root application user
RUN useradd --create-home appuser \
    && chown -R appuser:appuser /app

# Create persistent resume storage directory
RUN mkdir -p /app/storage/resumes \
    && chown -R appuser:appuser /app/storage

# Run application as non-root user
USER appuser

# Backend API port
EXPOSE 8000

# Start FastAPI application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
