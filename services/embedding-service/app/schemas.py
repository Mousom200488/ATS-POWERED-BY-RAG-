
from typing import List

from pydantic import BaseModel, Field, ConfigDict


class EmbeddingRequest(BaseModel):
    """Request for generating one text embedding."""

    model_config = ConfigDict(str_strip_whitespace=True)

    text: str = Field(
        ...,
        min_length=1,
        max_length=100000,
        description="Text to convert into an embedding vector"
    )


class BatchEmbeddingRequest(BaseModel):
    """Request for generating embeddings for multiple texts."""

    model_config = ConfigDict(str_strip_whitespace=True)

    texts: List[str] = Field(
        ...,
        min_length=1,
        max_length=128,
        description="List of texts to embed"
    )


class EmbeddingResponse(BaseModel):
    """Response containing one embedding vector."""

    model: str
    dimensions: int
    embedding: List[float]


class BatchEmbeddingResponse(BaseModel):
    """Response containing multiple embedding vectors."""

    model: str
    dimensions: int
    total_embeddings: int
    embeddings: List[List[float]]


class HealthResponse(BaseModel):
    """Embedding service health information."""

    status: str
    service: str
    model: str
    dimensions: int
