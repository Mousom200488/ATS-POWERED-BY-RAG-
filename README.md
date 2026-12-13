# ATS System

A local, containerized applicant tracking system for resume ingestion, candidate search, and evidence-grounded recruiter Q&A. The application uses a FastAPI backend, PostgreSQL, and separate parsing, chunking, embedding, retrieval, context-building, grounding, and LLM services.

## Requirements

- Docker Desktop with Docker Compose
- Ollama running on the host, with the models named in `.env`

## Start locally (PowerShell)

```powershell
Copy-Item .env.example .env
# Edit .env for your local configuration before starting.
docker compose up -d --build
docker compose ps
```

Open the frontend at `http://localhost:8080`. The FastAPI backend is available at `http://localhost:8000`; its OpenAPI page is at `http://localhost:8000/docs`.

Resume samples and real candidate documents are intentionally excluded from Git. To ingest resumes, upload PDF or DOCX files through the application. Configure Ollama model names and other local settings in `.env`.

## Stop the stack

```powershell
docker compose down
```

This leaves Docker volumes in place. Use the deployment notes in [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) for additional configuration details.
