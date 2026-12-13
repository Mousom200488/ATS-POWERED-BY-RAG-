from io import BytesIO
from uuid import uuid4

from fastapi import UploadFile

from app.models.candidate import Candidate
from app.routes import resumes as resume_routes


class Query:
    def __init__(self, value):
        self.value = value

    def filter(self, *conditions):
        return self

    def first(self):
        return self.value


class Database:
    def __init__(self, candidate):
        self.candidate = candidate
        self.added = []

    def query(self, model):
        if model is Candidate:
            return Query(self.candidate)
        raise AssertionError(f"Unexpected query model: {model}")

    def add(self, value):
        self.added.append(value)

    def flush(self):
        return None

    def commit(self):
        return None

    def refresh(self, value):
        if getattr(value, "resume_id", None) is None:
            value.resume_id = uuid4()


def test_upload_with_blank_optional_names_preserves_existing_candidate(monkeypatch, tmp_path):
    candidate = Candidate(
        phone_number="+15550101000",
        candidate_id="candidate-123",
        first_name="Mira",
        last_name="Voss",
        email="mira@example.test",
    )
    database = Database(candidate)
    monkeypatch.setattr(resume_routes, "STORAGE_PATH", tmp_path)

    async def fake_process_resume(**kwargs):
        return {"total_chunks": 1}

    monkeypatch.setattr(resume_routes, "process_resume", fake_process_resume)
    upload = UploadFile(filename="resume.pdf", file=BytesIO(b"%PDF-test"))

    response = __import__("asyncio").run(
        resume_routes.upload_resume(
            phone_number="+15550101000",
            first_name="",
            last_name="",
            email="",
            file=upload,
            db=database,
        )
    )

    assert response["candidate_id"] == "candidate-123"
    assert candidate.first_name == "Mira"
    assert candidate.last_name == "Voss"
    assert candidate.email == "mira@example.test"