
import os
import logging
import httpx

from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException

from app.schemas import (
    EmbeddingRequest,
    BatchEmbeddingRequest,
    EmbeddingResponse,
    BatchEmbeddingResponse,
    HealthResponse
)

from app.ollama_client import (
    OllamaClient,
    OllamaClientError
)

from app.embedding import (
    EmbeddingService,
    EmbeddingError
)

from app.batch_processor import BatchProcessor


# =====================================================
# LOGGING CONFIGURATION
# =====================================================

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s - %(levelname)s - %(name)s - %(message)s"
)

logger = logging.getLogger(__name__)


# =====================================================
# ENVIRONMENT CONFIGURATION
# =====================================================

OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL",
    "http://host.docker.internal:11434"
)

OLLAMA_MODEL = os.getenv(
    "OLLAMA_MODEL",
    "qwen3-embedding:0.6b"
)

EMBEDDING_DIMENSION = int(
    os.getenv("EMBEDDING_DIMENSION", "1024")
)

OLLAMA_TIMEOUT_SECONDS = float(
    os.getenv("OLLAMA_TIMEOUT_SECONDS", "120")
)

BATCH_SIZE = int(
    os.getenv("BATCH_SIZE", "16")
)

MAX_RETRIES = int(
    os.getenv("MAX_RETRIES", "3")
)


# =====================================================
# APPLICATION LIFECYCLE
# =====================================================

@asynccontextmanager
async def lifespan(app: FastAPI):

    logger.info("Starting Embedding Service")

    ollama_client = OllamaClient(
        base_url=OLLAMA_BASE_URL,
        model_name=OLLAMA_MODEL,
        timeout=OLLAMA_TIMEOUT_SECONDS
    )

    embedding_service = EmbeddingService(
        ollama_client=ollama_client,
        expected_dimensions=EMBEDDING_DIMENSION
    )

    batch_processor = BatchProcessor(
        batch_size=BATCH_SIZE,
        max_retries=MAX_RETRIES
    )

    app.state.ollama_client = ollama_client
    app.state.embedding_service = embedding_service
    app.state.batch_processor = batch_processor

    logger.info(
        "Embedding Service initialized. Model=%s Dimensions=%s",
        OLLAMA_MODEL,
        EMBEDDING_DIMENSION
    )

    try:
        yield
    finally:
        await ollama_client.close()
        logger.info("Embedding Service stopped")


# =====================================================
# FASTAPI APPLICATION
# =====================================================

app = FastAPI(
    title="ATS Embedding Service",
    description="Qwen3 embedding generation service for ATS RAG",
    version="1.0.0",
    lifespan=lifespan
)


# =====================================================
# HEALTH ENDPOINT
# =====================================================

@app.get(
    "/health",
    response_model=HealthResponse
)
async def health():

    return HealthResponse(
        status="healthy",
        service="embedding-service",
        model=OLLAMA_MODEL,
        dimensions=EMBEDDING_DIMENSION
    )


@app.get("/ready")
async def readiness():
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(
                f"{OLLAMA_BASE_URL.rstrip('/')}/api/tags"
            )
            response.raise_for_status()
            models = response.json().get("models", [])
            if not any(item.get("name") == OLLAMA_MODEL for item in models):
                raise HTTPException(
                    status_code=503,
                    detail=f"Configured embedding model {OLLAMA_MODEL} is unavailable",
                )
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=503, detail="Ollama is unavailable") from exc

    return {
        "status": "ready",
        "service": "embedding-service",
        "model": OLLAMA_MODEL,
        "dimensions": EMBEDDING_DIMENSION,
    }


# =====================================================
# SINGLE EMBEDDING ENDPOINT
# =====================================================

@app.post(
    "/embed",
    response_model=EmbeddingResponse
)
async def generate_embedding(
    request: EmbeddingRequest
):

    embedding_service = app.state.embedding_service

    try:

        vector = await embedding_service.generate_embedding(
            request.text
        )

        return EmbeddingResponse(
            model=OLLAMA_MODEL,
            dimensions=len(vector),
            embedding=vector
        )

    except (OllamaClientError, EmbeddingError) as exc:

        logger.exception("Embedding generation failed")

        raise HTTPException(
            status_code=502,
            detail=str(exc)
        ) from exc


# =====================================================
# BATCH EMBEDDING ENDPOINT
# =====================================================

@app.post(
    "/embed/batch",
    response_model=BatchEmbeddingResponse
)
async def generate_batch_embeddings(
    request: BatchEmbeddingRequest
):

    embedding_service = app.state.embedding_service
    batch_processor = app.state.batch_processor

    try:

        embeddings = await batch_processor.process(
            texts=request.texts,
            embedding_function=embedding_service.generate_embeddings
        )

        return BatchEmbeddingResponse(
            model=OLLAMA_MODEL,
            dimensions=EMBEDDING_DIMENSION,
            total_embeddings=len(embeddings),
            embeddings=embeddings
        )

    except (OllamaClientError, EmbeddingError) as exc:

        logger.exception("Batch embedding generation failed")

        raise HTTPException(
            status_code=502,
            detail=str(exc)
        ) from exc


# =====================================================
# APPLICATION ENTRY POINT
# =====================================================

@app.get("/")
async def root():

    return {
        "service": "ATS Embedding Service",
        "model": OLLAMA_MODEL,
        "dimensions": EMBEDDING_DIMENSION,
        "status": "running"
    }
