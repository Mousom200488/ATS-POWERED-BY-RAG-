import os
from datetime import datetime, timezone
from uuid import uuid4

import pytest
import psycopg
from psycopg.rows import dict_row

from app.hybrid_search import hybrid_search
from app.vector_search import search_vectors


DATABASE_URL = os.getenv("ATS_TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(
    not DATABASE_URL,
    reason="Set ATS_TEST_DATABASE_URL to an isolated disposable database",
)


def test_real_retrieval_scopes_candidates_and_latest_resume():
    candidate_ids = [str(uuid4()), str(uuid4())]
    phone_numbers = ["+15550101881", "+15550101882"]
    resume_ids = [str(uuid4()), str(uuid4()), str(uuid4())]
    chunk_ids = [str(uuid4()), str(uuid4()), str(uuid4())]
    vectors = [1.0] + [0.0] * 1023
    vector_literal = "[" + ",".join(str(value) for value in vectors) + "]"

    with psycopg.connect(DATABASE_URL, row_factory=dict_row) as conn:
        database_name = conn.execute("SELECT current_database() AS name").fetchone()["name"]
        if "test" not in database_name.lower():
            raise AssertionError("Integration tests require a disposable database with 'test' in its name")

        try:
            for candidate_id, phone in zip(candidate_ids, phone_numbers):
                conn.execute(
                    "INSERT INTO candidates (candidate_id, phone_number, first_name) VALUES (%s, %s, %s)",
                    (candidate_id, phone, f"Test {candidate_id[:6]}"),
                )

            created_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
            resume_rows = [
                (resume_ids[0], candidate_ids[0], phone_numbers[0], "old AWS Kubernetes evidence", created_at),
                (resume_ids[1], candidate_ids[0], phone_numbers[0], "latest AWS EKS evidence", datetime(2026, 2, 1, tzinfo=timezone.utc)),
                (resume_ids[2], candidate_ids[1], phone_numbers[1], "Azure Kubernetes evidence", datetime(2026, 2, 2, tzinfo=timezone.utc)),
            ]

            for index, (resume_id, candidate_id, phone, text, processed_at) in enumerate(resume_rows):
                conn.execute(
                    """INSERT INTO resumes
                       (resume_id, candidate_id, phone_number, original_filename,
                        storage_path, file_extension, mime_type, file_size_bytes,
                        processing_status, processed_at, uploaded_at)
                       VALUES (%s, %s, %s, %s, %s, 'pdf', 'application/pdf', 1,
                               'COMPLETED', %s, %s)""",
                    (resume_id, candidate_id, phone, f"{resume_id}.pdf", f"/tmp/{resume_id}.pdf", processed_at, processed_at),
                )
                conn.execute(
                    """INSERT INTO resume_chunks
                       (chunk_id, candidate_id, resume_id, chunk_index, chunk_text, token_count)
                       VALUES (%s, %s, %s, 0, %s, 4)""",
                    (chunk_ids[index], candidate_id, resume_id, text),
                )
                conn.execute(
                    """INSERT INTO chunk_embeddings
                       (chunk_id, model_name, embedding, embedding_dimension)
                       VALUES (%s, 'test-model', %s::vector, 1024)""",
                    (chunk_ids[index], vector_literal),
                )

            global_results = hybrid_search(
                conn=conn,
                query_embedding=vectors,
                query_text="Kubernetes",
                model_name="test-model",
                top_k=10,
                candidate_limit=10,
                candidate_ids=candidate_ids,
                latest_only=True,
            )
            assert {str(row["candidate_id"]) for row in global_results} == set(candidate_ids)
            assert all(str(row["resume_id"]) != resume_ids[0] for row in global_results)

            pinned_old_resume = search_vectors(
                conn=conn,
                query_embedding=vectors,
                model_name="test-model",
                candidate_id=candidate_ids[0],
                resume_id=resume_ids[0],
                top_k=10,
            )
            assert len(pinned_old_resume) == 1
            assert str(pinned_old_resume[0]["resume_id"]) == resume_ids[0]
            assert str(pinned_old_resume[0]["candidate_id"]) == candidate_ids[0]
        finally:
            conn.execute("DELETE FROM chunk_embeddings WHERE chunk_id = ANY(%s::uuid[])", (chunk_ids,))
            conn.execute("DELETE FROM resume_chunks WHERE chunk_id = ANY(%s::uuid[])", (chunk_ids,))
            conn.execute("DELETE FROM resumes WHERE resume_id = ANY(%s::uuid[])", (resume_ids,))
            conn.execute("DELETE FROM candidates WHERE candidate_id = ANY(%s::varchar[])", (candidate_ids,))