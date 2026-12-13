from uuid import uuid4

from app.keyword_search import search_keywords
from app.vector_search import search_vectors


class Cursor:
    def fetchall(self):
        return []


class Connection:
    def execute(self, statement, params):
        self.statement = statement
        self.params = params
        return Cursor()


def test_vector_search_selects_candidate_metadata_and_latest_completed_resume():
    connection = Connection()
    search_vectors(
        conn=connection,
        query_embedding=[0.1, 0.2],
        model_name="test-model",
        candidate_id="candidate-123",
        resume_id=uuid4(),
        latest_only=True,
    )

    assert "rc.candidate_id" in connection.statement
    assert "INNER JOIN candidates c" in connection.statement
    assert "c.profile_data" not in connection.statement
    assert "r.processing_status = 'COMPLETED'" in connection.statement
    assert "latest.resume_id" in connection.statement
    assert "rc.candidate_id = %s" in connection.statement


def test_keyword_search_supports_candidate_set_filters():
    connection = Connection()
    search_keywords(
        conn=connection,
        query_text="AWS networking",
        candidate_ids=["candidate-a", "candidate-b"],
    )

    assert "rc.candidate_id = ANY(%s::varchar[])" in connection.statement
    assert ["candidate-a", "candidate-b"] in connection.params