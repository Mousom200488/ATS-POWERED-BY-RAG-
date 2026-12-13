
import httpx
import logging

from typing import List


logger = logging.getLogger(__name__)


class OllamaClientError(Exception):
    """Custom exception for Ollama communication failures."""

    def __init__(self, message: str, retryable: bool = False):
        super().__init__(message)
        self.retryable = retryable


class OllamaClient:

    def __init__(
        self,
        base_url: str,
        model_name: str,
        timeout: float = 120.0
    ):

        self.base_url = base_url.rstrip("/")
        self.model_name = model_name
        self.timeout = timeout

        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(timeout)
        )

    async def embed(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings using Ollama /api/embed.
        Supports both single-text and batch input.
        """

        if not texts:
            raise OllamaClientError(
                "Embedding input cannot be empty."
            )

        payload = {
            "model": self.model_name,
            "input": texts
        }

        endpoint = f"{self.base_url}/api/embed"

        try:

            response = await self.client.post(
                endpoint,
                json=payload
            )

            if response.status_code == 429 or response.status_code >= 500:
                raise OllamaClientError(
                    f"Ollama server returned HTTP {response.status_code}",
                    retryable=True
                )

            response.raise_for_status()

            result = response.json()

            embeddings = result.get("embeddings")

            if not isinstance(embeddings, list):
                raise OllamaClientError(
                    "Ollama response does not contain embeddings."
                )

            if len(embeddings) != len(texts):
                raise OllamaClientError(
                    "Number of returned embeddings does not match input count."
                )

            logger.info(
                "Generated %s embeddings using %s",
                len(embeddings),
                self.model_name
            )

            return embeddings

        except httpx.TimeoutException as exc:

            raise OllamaClientError(
                "Ollama request timed out.",
                retryable=True
            ) from exc

        except httpx.RequestError as exc:

            raise OllamaClientError(
                f"Unable to connect to Ollama: {exc}",
                retryable=True
            ) from exc

        except httpx.HTTPStatusError as exc:

            raise OllamaClientError(
                f"Ollama HTTP error: {exc.response.status_code}"
            ) from exc

        except ValueError as exc:

            raise OllamaClientError(
                "Invalid JSON response from Ollama."
            ) from exc

    async def close(self):
        """Close the HTTP client."""

        await self.client.aclose()
