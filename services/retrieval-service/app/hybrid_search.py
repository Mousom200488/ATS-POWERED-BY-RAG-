from typing import Optional
from uuid import UUID
from collections import defaultdict

from psycopg import Connection

from app.vector_search import search_vectors
from app.keyword_search import search_keywords
from app.ranking import reciprocal_rank_fusion


def diversify_candidates(
    ranked_results: list[dict],
    top_k: int,
    max_per_candidate: int = 3,
) -> list[dict]:
    selected = []
    counts: dict[str, int] = defaultdict(int)

    for result in ranked_results:
        candidate_id = str(result.get("candidate_id") or "").strip()
        if not candidate_id:
            continue
        if counts[candidate_id] >= max_per_candidate:
            continue
        counts[candidate_id] += 1
        selected.append(result)
        if len(selected) >= top_k:
            break

    return selected


def hybrid_search(
    conn: Connection,
    query_embedding: list[float],
    query_text: str,
    model_name: str,
    top_k: int = 10,
    candidate_limit: int = 50,
    candidate_id: Optional[str] = None,
    candidate_ids: Optional[list[str]] = None,
    phone_number: Optional[str] = None,
    resume_id: Optional[UUID] = None,
    section_name: Optional[str] = None,
    latest_only: bool = False,
    recent_only: bool = False,
) -> list[dict]:

    vector_results = search_vectors(
        conn=conn,
        query_embedding=query_embedding,
        model_name=model_name,
        top_k=candidate_limit,
        candidate_id=candidate_id,
        candidate_ids=candidate_ids,
        phone_number=phone_number,
        resume_id=resume_id,
        section_name=section_name,
        latest_only=latest_only,
        recent_only=recent_only,
    )

    keyword_results = search_keywords(
        conn=conn,
        query_text=query_text,
        top_k=candidate_limit,
        candidate_id=candidate_id,
        candidate_ids=candidate_ids,
        phone_number=phone_number,
        resume_id=resume_id,
        section_name=section_name,
        latest_only=latest_only,
        recent_only=recent_only,
    )

    candidate_pool = reciprocal_rank_fusion(
        vector_results=vector_results,
        keyword_results=keyword_results,
        top_k=min(candidate_limit * 2, 400),
    )

    if candidate_id is None and phone_number is None and resume_id is None:
        return diversify_candidates(candidate_pool, top_k=top_k)

    return candidate_pool[:top_k]
