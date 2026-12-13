import asyncio

import app.main as chunk_service
from app.schemas import ChunkRequest


def test_active_chunk_endpoint_respects_token_limit_and_overlap(monkeypatch):
    monkeypatch.setattr(chunk_service, "CHUNK_SIZE", 4)
    monkeypatch.setattr(chunk_service, "OVERLAP", 1)
    request = ChunkRequest.model_validate({
        "document_text": "one two three four five six seven eight nine",
        "metadata": {
            "phone_number": "+15550101000",
            "resume_id": "resume-1",
            "candidate_id": "candidate-1",
            "file_name": "resume.docx",
        },
    })

    response = asyncio.run(chunk_service.chunk_document(request))

    assert [chunk.content for chunk in response.chunks] == [
        "one two three four",
        "four five six seven",
        "seven eight nine",
    ]
    assert all(chunk.metadata.token_count <= 4 for chunk in response.chunks)
    assert response.chunks[0].metadata.candidate_id == "candidate-1"
    assert response.chunks[0].metadata.start_offset == 0
    assert response.chunks[0].metadata.end_offset == len("one two three four")


def test_active_chunk_endpoint_splits_unbroken_text(monkeypatch):
    monkeypatch.setattr(chunk_service, "CHUNK_SIZE", 4)
    monkeypatch.setattr(chunk_service, "OVERLAP", 1)
    request = ChunkRequest.model_validate({
        "document_text": "one two three four five six seven eight",
        "metadata": {
            "phone_number": "+15550101000",
            "resume_id": "resume-1",
            "candidate_id": "candidate-1",
        },
    })

    response = asyncio.run(chunk_service.chunk_document(request))

    assert [chunk.content for chunk in response.chunks] == [
        "one two three four",
        "four five six seven",
        "seven eight",
    ]
