from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

from fastapi.testclient import TestClient

from app.database import get_db
from app.main import app
from app.routes import chat as chat_routes
from app.routes import search as search_routes


def test_global_search_contract_requires_no_phone(monkeypatch):
    async def fake_search_candidates(question, candidate_ids=None, top_k=None):
        assert question == "Find candidates with AWS experience"
        assert candidate_ids is None
        return {"question": question, "count": 0, "results": [], "message": "No evidence"}

    monkeypatch.setattr(search_routes, "search_candidates", fake_search_candidates)
    monkeypatch.setitem(app.dependency_overrides, get_db, lambda: object())

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/search/candidates",
            json={"question": "Find candidates with AWS experience"},
        )

    assert response.status_code == 200
    assert response.json()["count"] == 0


def test_chat_contract_forwards_question_and_candidate_id_separately(monkeypatch):
    resume_id = uuid4()
    candidate = SimpleNamespace(candidate_id="candidate-123", phone_number="+15550101000")
    resume = SimpleNamespace(resume_id=resume_id)
    captured = {}

    monkeypatch.setattr(chat_routes, "find_candidate", lambda *args, **kwargs: candidate)
    monkeypatch.setattr(chat_routes, "latest_completed_resume", lambda *args, **kwargs: resume)

    async def fake_ask_rag(**kwargs):
        captured.update(kwargs)
        return {
            "answer": "Evidence summary [C1].",
            "category": "candidate_skills",
            "grounded": True,
            "decision": "accept",
            "citations": [],
        }

    monkeypatch.setattr(chat_routes, "ask_rag", fake_ask_rag)
    monkeypatch.setitem(app.dependency_overrides, get_db, lambda: object())

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/chat/",
            json={
                "question": "Which AWS services are listed?",
                "candidate_id": "candidate-123",
            },
        )

    assert response.status_code == 200
    assert captured["question"] == "Which AWS services are listed?"
    assert captured["candidate_id"] == "candidate-123"
    assert captured["phone_number"] == "+15550101000"
    assert captured["resume_id"] == str(resume_id)


def test_candidate_resume_detail_contract_includes_status_text_and_chunk_count(monkeypatch):
    resume_id = uuid4()
    resume = SimpleNamespace(
        resume_id=resume_id,
        candidate_id="candidate-123",
        original_filename="resume.docx",
        file_extension="docx",
        processing_status="COMPLETED",
        processing_error=None,
        uploaded_at=datetime.now(timezone.utc),
        processed_at=datetime.now(timezone.utc),
        mime_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        file_size_bytes=128,
        checksum_sha256="a" * 64,
        extracted_text="AWS and Terraform resume evidence",
        parser_version="2.0.0",
    )

    class Query:
        def __init__(self, value):
            self.value = value

        def filter(self, *conditions):
            return self

        def first(self):
            return resume

        def count(self):
            return 3

    class Database:
        def query(self, model):
            return Query(resume)

    monkeypatch.setitem(app.dependency_overrides, get_db, lambda: Database())

    with TestClient(app) as client:
        response = client.get(
            f"/api/v1/candidates/id/candidate-123/resumes/{resume_id}"
        )

    assert response.status_code == 200
    payload = response.json()
    assert payload["candidate_id"] == "candidate-123"
    assert payload["processing_status"] == "COMPLETED"
    assert payload["extracted_text"] == "AWS and Terraform resume evidence"
    assert payload["chunk_count"] == 3