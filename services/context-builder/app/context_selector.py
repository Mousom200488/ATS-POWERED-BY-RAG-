
from typing import Any


def get_relevance_score(chunk: dict[str, Any]) -> float:
    """
    Read the available ranking score from Retrieval Service.
    Higher scores indicate more relevant evidence.
    """

    for field in ("rrf_score", "similarity_score", "keyword_score"):
        value = chunk.get(field)

        if value is not None:
            try:
                return float(value)
            except (TypeError, ValueError):
                continue

    return 0.0


def select_context(
    chunks: list[dict[str, Any]],
    max_chunks: int = 10,
    min_score: float = 0.0,
) -> list[dict[str, Any]]:

    eligible_chunks = [
        chunk for chunk in chunks
        if chunk.get("chunk_text")
        and get_relevance_score(chunk) >= min_score
    ]

    ranked_chunks = sorted(
        eligible_chunks,
        key=get_relevance_score,
        reverse=True,
    )

    return ranked_chunks[:max_chunks]
