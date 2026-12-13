
import math
import logging

from typing import List

from app.ollama_client import OllamaClient


logger = logging.getLogger(__name__)


class EmbeddingError(Exception):
    """Raised when embedding generation or validation fails."""


class EmbeddingService:

    def __init__(
        self,
        ollama_client: OllamaClient,
        expected_dimensions: int = 1024
    ):

        self.ollama_client = ollama_client
        self.expected_dimensions = expected_dimensions

    async def generate_embeddings(
        self,
        texts: List[str]
    ) -> List[List[float]]:
        """
        Generate and validate embeddings.
        """

        if not texts:
            raise EmbeddingError(
                "At least one input text is required."
            )

        embeddings = await self.ollama_client.embed(texts)

        validated_embeddings = []

        for index, vector in enumerate(embeddings):

            if not isinstance(vector, list):
                raise EmbeddingError(
                    f"Invalid vector format at index {index}."
                )

            if len(vector) != self.expected_dimensions:
                raise EmbeddingError(
                    f"Expected {self.expected_dimensions} dimensions, "
                    f"received {len(vector)} at index {index}."
                )

            validated_vector = []

            for value in vector:

                if not isinstance(value, (int, float)):
                    raise EmbeddingError(
                        f"Non-numeric vector value at index {index}."
                    )

                if not math.isfinite(value):
                    raise EmbeddingError(
                        f"Non-finite vector value at index {index}."
                    )

                validated_vector.append(float(value))

            validated_embeddings.append(validated_vector)

        logger.info(
            "Validated %s embeddings with %s dimensions",
            len(validated_embeddings),
            self.expected_dimensions
        )

        return validated_embeddings

    async def generate_embedding(self, text: str) -> List[float]:
        """Generate a single embedding."""

        results = await self.generate_embeddings([text])

        return results[0]
