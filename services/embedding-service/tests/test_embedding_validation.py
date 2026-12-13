import asyncio

import pytest

from app.embedding import EmbeddingError, EmbeddingService


class StubOllamaClient:
    def __init__(self, vectors):
        self.vectors = vectors

    async def embed(self, texts):
        return self.vectors


def test_embedding_service_rejects_wrong_vector_dimension():
    service = EmbeddingService(StubOllamaClient([[0.1, 0.2]]), expected_dimensions=3)

    with pytest.raises(EmbeddingError, match="Expected 3 dimensions"):
        asyncio.run(service.generate_embeddings(["resume chunk"]))


def test_embedding_service_rejects_non_finite_values():
    service = EmbeddingService(
        StubOllamaClient([[0.1, float("nan")]]),
        expected_dimensions=2,
    )

    with pytest.raises(EmbeddingError, match="Non-finite"):
        asyncio.run(service.generate_embeddings(["resume chunk"]))