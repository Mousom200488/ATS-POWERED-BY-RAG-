from app.main import ContextBuildRequest, build_context


def test_context_builder_excludes_other_candidate_evidence():
    payload = ContextBuildRequest.model_validate({
        "candidate_id": "candidate-a",
        "query": "What cloud skills are listed?",
        "chunks": [
            {
                "candidate_id": "candidate-a",
                "phone_number": "+15550101001",
                "resume_id": "resume-a",
                "chunk_id": "chunk-a",
                "chunk_index": 0,
                "chunk_text": "AWS EKS and Terraform experience",
                "rrf_score": 0.03,
            },
            {
                "candidate_id": "candidate-b",
                "phone_number": "+15550101002",
                "resume_id": "resume-b",
                "chunk_id": "chunk-b",
                "chunk_index": 0,
                "chunk_text": "Azure AKS experience",
                "rrf_score": 0.04,
            },
        ],
    })

    response = build_context(payload)

    assert response["candidate_id"] == "candidate-a"
    assert [item["candidate_id"] for item in response["context"]] == ["candidate-a"]
    assert [item["candidate_id"] for item in response["citations"]] == ["candidate-a"]