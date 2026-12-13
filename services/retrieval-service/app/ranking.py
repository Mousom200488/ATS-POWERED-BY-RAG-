
from typing import Any


RRF_K = 60


def reciprocal_rank_fusion(
    vector_results: list[dict[str, Any]],
    keyword_results: list[dict[str, Any]],
    top_k: int = 10,
) -> list[dict[str, Any]]:

    combined: dict[str, dict[str, Any]] = {}

    for rank, result in enumerate(vector_results, start=1):
        chunk_id = str(result["chunk_id"])

        if chunk_id not in combined:
            combined[chunk_id] = {
                **result,
                "vector_rank": None,
                "keyword_rank": None,
                "rrf_score": 0.0,
            }

        combined[chunk_id]["vector_rank"] = rank
        combined[chunk_id]["rrf_score"] += (
            1.0 / (RRF_K + rank)
        )

    for rank, result in enumerate(keyword_results, start=1):
        chunk_id = str(result["chunk_id"])

        if chunk_id not in combined:
            combined[chunk_id] = {
                **result,
                "vector_rank": None,
                "keyword_rank": None,
                "rrf_score": 0.0,
            }

        combined[chunk_id]["keyword_rank"] = rank
        combined[chunk_id]["rrf_score"] += (
            1.0 / (RRF_K + rank)
        )

    ranked_results = sorted(
        combined.values(),
        key=lambda item: item["rrf_score"],
        reverse=True,
    )

    return ranked_results[:top_k]
