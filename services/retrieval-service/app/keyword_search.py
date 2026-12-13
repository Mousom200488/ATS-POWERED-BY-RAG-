from typing import Optional
from uuid import UUID

from psycopg import Connection

from app.filters import build_filter_conditions


def search_keywords(
    conn: Connection,
    query_text: str,
    top_k: int = 10,
    candidate_id: Optional[str] = None,
    candidate_ids: Optional[list[str]] = None,
    phone_number: Optional[str] = None,
    resume_id: Optional[UUID] = None,
    section_name: Optional[str] = None,
    latest_only: bool = False,
    recent_only: bool = False,
) -> list[dict]:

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
        WITH search_query AS (
            SELECT plainto_tsquery('english', %s) AS query
        )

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

            ts_rank_cd(
                to_tsvector('english', rc.chunk_text),
                search_query.query
            ) AS keyword_score

        FROM resume_chunks rc

        INNER JOIN resumes r
            ON rc.resume_id = r.resume_id

        INNER JOIN candidates c
            ON c.candidate_id = rc.candidate_id

        CROSS JOIN search_query

        WHERE
            to_tsvector('english', rc.chunk_text)
                @@ search_query.query

            {filter_sql}

        ORDER BY keyword_score DESC

        LIMIT %s
    """

    params = [
        query_text,
        *filter_params,
        top_k,
    ]

    cursor = conn.execute(sql, params)

    return cursor.fetchall()
