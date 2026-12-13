import math
import os
from contextlib import asynccontextmanager
from typing import Optional
from uuid import UUID

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator
from psycopg import Error as PsycopgError
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool, PoolTimeout

from app.vector_search import search_vectors
from app.keyword_search import search_keywords
from app.hybrid_search import hybrid_search
from app.config import normalize_database_url


DATABASE_URL = os.getenv("DATABASE_URL") or os.getenv("RETRIEVAL_DATABASE_URL")
if DATABASE_URL:
    DATABASE_URL = normalize_database_url(DATABASE_URL)

EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL",
    "qwen3-embedding:0.6b",
)

EMBEDDING_DIMENSION = int(
    os.getenv("EMBEDDING_DIMENSION", "1024")
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL is not configured")

    pool = ConnectionPool(
        conninfo=DATABASE_URL,
        min_size=1,
        max_size=10,
        kwargs={"row_factory": dict_row},
        open=False,
    )

    pool.open()
    pool.wait(timeout=30)

    app.state.db_pool = pool

    yield

    pool.close()


app = FastAPI(
    title="ATS Retrieval Service",
    description="Vector, keyword and hybrid resume retrieval",
    version="1.0.0",
    lifespan=lifespan,
)


class SearchFilters(BaseModel):
    model_config = ConfigDict(extra="forbid")

    candidate_id: Optional[str] = Field(default=None, min_length=1, max_length=64)
    candidate_ids: Optional[list[str]] = Field(default=None, max_length=100)

    phone_number: Optional[str] = Field(
        default=None,
        min_length=3,
        max_length=30,
    )

    resume_id: Optional[UUID] = None

    section_name: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=150,
    )
    latest_only: bool = False
    recent_only: bool = False


class VectorSearchRequest(SearchFilters):
    query_embedding: list[float]

    model_name: str = EMBEDDING_MODEL

    top_k: int = Field(
        default=10,
        ge=1,
        le=200,
    )

    @field_validator("query_embedding")
    @classmethod
    def validate_embedding(cls, value):
        if len(value) != EMBEDDING_DIMENSION:
            raise ValueError(
                f"Expected {EMBEDDING_DIMENSION} dimensions, "
                f"received {len(value)}"
            )

        if not all(math.isfinite(x) for x in value):
            raise ValueError(
                "Embedding contains non-finite values"
            )

        return value


class KeywordSearchRequest(SearchFilters):
    query_text: str = Field(
        min_length=2,
        max_length=2000,
    )

    top_k: int = Field(
        default=10,
        ge=1,
        le=50,
    )


class HybridSearchRequest(VectorSearchRequest):
    query_text: str = Field(
        min_length=2,
        max_length=2000,
    )

    candidate_limit: int = Field(
        default=50,
        ge=1,
        le=200,
    )


def get_db_pool(request: Request):
    pool = getattr(
        request.app.state,
        "db_pool",
        None,
    )

    if pool is None:
        raise HTTPException(
            status_code=503,
            detail="Database connection pool is unavailable",
        )

    return pool


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "retrieval-service",
        "version": "1.0.0",
    }


@app.get("/ready")
def readiness(request: Request):
    pool = get_db_pool(request)

    try:
        with pool.connection(timeout=3) as conn:
            conn.execute("SELECT 1")

        return {
            "status": "ready",
            "database": "connected",
        }

    except (PsycopgError, PoolTimeout):
        raise HTTPException(
            status_code=503,
            detail="Database is not ready",
        )


@app.post("/search/vector")
def vector_search_endpoint(
    payload: VectorSearchRequest,
    request: Request,
):
    pool = get_db_pool(request)

    try:
        with pool.connection() as conn:
            results = search_vectors(
                conn=conn,
                query_embedding=payload.query_embedding,
                model_name=payload.model_name,
                top_k=payload.top_k,
                candidate_id=payload.candidate_id,
                candidate_ids=payload.candidate_ids,
                phone_number=payload.phone_number,
                resume_id=payload.resume_id,
                section_name=payload.section_name,
                latest_only=payload.latest_only,
                recent_only=payload.recent_only,
            )

        return {
            "search_type": "vector",
            "count": len(results),
            "results": results,
        }

    except (PsycopgError, PoolTimeout):
        raise HTTPException(
            status_code=503,
            detail="Vector search database operation failed",
        )


@app.post("/search/keyword")
def keyword_search_endpoint(
    payload: KeywordSearchRequest,
    request: Request,
):
    pool = get_db_pool(request)

    try:
        with pool.connection() as conn:
            results = search_keywords(
                conn=conn,
                query_text=payload.query_text,
                top_k=payload.top_k,
                candidate_id=payload.candidate_id,
                candidate_ids=payload.candidate_ids,
                phone_number=payload.phone_number,
                resume_id=payload.resume_id,
                section_name=payload.section_name,
                latest_only=payload.latest_only,
                recent_only=payload.recent_only,
            )

        return {
            "search_type": "keyword",
            "count": len(results),
            "results": results,
        }

    except (PsycopgError, PoolTimeout):
        raise HTTPException(
            status_code=503,
            detail="Keyword search database operation failed",
        )


@app.post("/search/hybrid")
def hybrid_search_endpoint(
    payload: HybridSearchRequest,
    request: Request,
):
    pool = get_db_pool(request)

    try:
        with pool.connection() as conn:
            results = hybrid_search(
                conn=conn,
                query_embedding=payload.query_embedding,
                query_text=payload.query_text,
                model_name=payload.model_name,
                top_k=payload.top_k,
                candidate_limit=payload.candidate_limit,
                candidate_id=payload.candidate_id,
                candidate_ids=payload.candidate_ids,
                phone_number=payload.phone_number,
                resume_id=payload.resume_id,
                section_name=payload.section_name,
                latest_only=payload.latest_only,
                recent_only=payload.recent_only,
            )

        return {
            "search_type": "hybrid",
            "count": len(results),
            "results": results,
        }

    except (PsycopgError, PoolTimeout):
        raise HTTPException(
            status_code=503,
            detail="Hybrid search database operation failed",
        )
