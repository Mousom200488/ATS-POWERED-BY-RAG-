from typing import Optional
from uuid import UUID

from psycopg import Connection

from app.filters import build_filter_conditions


def search_vectors(
    conn: Connection,
    query_embedding: list[float],
    model_name: str,
    top_k: int = 10,
    candidate_id: Optional[str] = None,
    candidate_ids: Optional[list[str]] = None,
    phone_number: Optional[str] = None,
    resume_id: Optional[UUID] = None,
    section_name: Optional[str] = None,
    latest_only: bool = False,
    recent_only: bool = False,
) -> list[dict]:

    embedding_literal = "[" + ",".join(
        str(float(value)) for value in query_embedding
    ) + "]"

    filters, filter_params = build_filter_conditions(
        candidate_id=candidate_id,
        candidate_ids=candidate_ids,
        phone_number=phone_number,
        resume_id=resume_id,
        section_name=section_name,
        latest_only=latest_only,
        recent_only=recent_only,
    )

    filter_sql = ""

    if filters:
        filter_sql = " AND " + " AND ".join(filters)

    sql = f"""
        SELECT
            rc.chunk_id,
            rc.resume_id,
            rc.candidate_id,
            r.phone_number,
            r.original_filename,
            c.first_name,
            c.last_name,
            c.email,
            c.skills,
            c.experience_years,
            rc.chunk_index,
            rc.section_name,
            rc.chunk_text,
            rc.token_count,
            ce.model_name,
            ce.embedding <=> %s::vector AS cosine_distance,
            1 - (ce.embedding <=> %s::vector) AS similarity_score

        FROM resume_chunks rc

        INNER JOIN chunk_embeddings ce
            ON rc.chunk_id = ce.chunk_id

        INNER JOIN resumes r
            ON rc.resume_id = r.resume_id

        INNER JOIN candidates c
            ON c.candidate_id = rc.candidate_id

        WHERE
            ce.model_name = %s
            {filter_sql}

        ORDER BY ce.embedding <=> %s::vector

        LIMIT %s
    """

    params = [
        embedding_literal,
        embedding_literal,
        model_name,
        *filter_params,
        embedding_literal,
        top_k,
    ]

    cursor = conn.execute(sql, params)

    return cursor.fetchall()
