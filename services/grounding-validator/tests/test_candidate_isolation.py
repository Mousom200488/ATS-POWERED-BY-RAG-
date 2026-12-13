from app.grounding_engine import validate_grounding


def test_grounding_rejects_citation_from_another_candidate():
    citations = [{
        "citation_id": "C1",
        "candidate_id": "candidate-b",
        "resume_id": "resume-b",
        "chunk_id": "chunk-b",
        "source_text": "AWS EKS platform work",
    }]
    evidence = [{
        "candidate_id": "candidate-b",
        "resume_id": "resume-b",
        "chunk_id": "chunk-b",
        "chunk_text": "AWS EKS platform work",
    }]

    result = validate_grounding(
        phone_number=None,
        candidate_id="candidate-a",
        answer="AWS EKS platform work [C1].",
        citations=citations,
        evidence=evidence,
    )

    assert result["decision"] == "reject"
    assert result["grounded"] is False


def test_grounding_rejects_numbers_not_present_in_cited_evidence():
    citation = {
        "citation_id": "C1",
        "candidate_id": "candidate-a",
        "resume_id": "resume-a",
        "chunk_id": "chunk-a",
        "source_text": "Managed 5 AWS services",
    }
    evidence = [{
        "candidate_id": "candidate-a",
        "resume_id": "resume-a",
        "chunk_id": "chunk-a",
        "chunk_text": "Managed 5 AWS services",
    }]

    result = validate_grounding(
        phone_number=None,
        candidate_id="candidate-a",
        answer="Managed 12 AWS services [C1].",
        citations=[citation],
        evidence=evidence,
    )

    assert result["decision"] == "review"
    assert result["claim_validation"]["claims"][0]["unsupported_numbers"] == ["12"]


def test_grounding_accepts_exact_tool_name_with_generic_label():
    citation = {
        "citation_id": "C1",
        "candidate_id": "candidate-a",
        "resume_id": "resume-a",
        "chunk_id": "chunk-a",
        "source_text": "Core Skills: AWS EKS Terraform VPC",
    }
    evidence = [{
        "candidate_id": "candidate-a",
        "resume_id": "resume-a",
        "chunk_id": "chunk-a",
        "chunk_text": citation["source_text"],
    }]

    result = validate_grounding(
        phone_number=None,
        candidate_id="candidate-a",
        answer="Infrastructure automation tools listed: Terraform [C1].",
        citations=[citation],
        evidence=evidence,
    )

    assert result["decision"] == "accept"