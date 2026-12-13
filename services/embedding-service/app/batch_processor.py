
import asyncio
import logging

from typing import List, Callable, Awaitable

from app.ollama_client import OllamaClientError


logger = logging.getLogger(__name__)


class BatchProcessor:

    def __init__(
        self,
        batch_size: int = 16,
        max_retries: int = 3,
        initial_backoff: float = 1.0
    ):

        self.batch_size = batch_size
        self.max_retries = max_retries
        self.initial_backoff = initial_backoff

    async def process(
        self,
        texts: List[str],
        embedding_function: Callable[
            [List[str]],
            Awaitable[List[List[float]]]
        ]
    ) -> List[List[float]]:
        """
        Process texts in batches with retry and exponential backoff.
        """

        if not texts:
            return []

        all_embeddings = []

        total_batches = (
            len(texts) + self.batch_size - 1
        ) // self.batch_size

        for batch_number, start_index in enumerate(
            range(0, len(texts), self.batch_size),
            start=1
        ):

            batch = texts[
                start_index:start_index + self.batch_size
            ]

            logger.info(
                "Processing batch %s/%s with %s texts",
                batch_number,
                total_batches,
                len(batch)
            )

            embeddings = await self._process_batch(
                batch,
                embedding_function,
                batch_number
            )

            all_embeddings.extend(embeddings)

        return all_embeddings

    async def _process_batch(
        self,
        batch: List[str],
        embedding_function: Callable[
            [List[str]],
            Awaitable[List[List[float]]]
        ],
        batch_number: int
    ) -> List[List[float]]:

        for attempt in range(self.max_retries + 1):

            try:

                return await embedding_function(batch)

            except OllamaClientError as exc:

                if not exc.retryable:
                    raise

                if attempt >= self.max_retries:

                    logger.error(
                        "Batch %s failed after %s attempts",
                        batch_number,
                        attempt + 1
                    )

                    raise

                delay = (
                    self.initial_backoff * (2 ** attempt)
                )

                logger.warning(
                    "Batch %s failed. Retrying in %.1f seconds. "
                    "Attempt %s/%s. Error: %s",
                    batch_number,
                    delay,
                    attempt + 1,
                    self.max_retries,
                    exc
                )

                await asyncio.sleep(delay)

        raise RuntimeError(
            f"Batch {batch_number} processing failed."
        )
