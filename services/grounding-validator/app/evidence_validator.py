
from typing import Any


def validate_evidence(
    citations: list[dict[str, Any]],
    evidence: list[dict[str, Any]],
    phone_number: str | None,
    candidate_id: str | None = None,
) -> dict[str, Any]:

    errors = []
    valid_citations = []

    evidence_map = {}

    # Index retrieved evidence by chunk ID.
    for item in evidence:
        chunk_id = str(item.get("chunk_id", "")).strip()

        if not chunk_id:
            errors.append({
                "chunk_id": None,
                "reason": "Evidence chunk ID is missing"
            })
            continue

        if chunk_id in evidence_map:
            errors.append({
                "chunk_id": chunk_id,
                "reason": "Duplicate evidence chunk ID"
            })
            continue

        evidence_map[chunk_id] = item

    # Verify every citation against its retrieved evidence.
    for citation in citations:

        citation_id = str(
            citation.get("citation_id", "")
        ).strip()

        chunk_id = str(
            citation.get("chunk_id", "")
        ).strip()

        if candidate_id and str(citation.get("candidate_id", "")).strip() != candidate_id:
            errors.append({
                "citation_id": citation_id,
                "reason": "Citation candidate_id mismatch"
            })
            continue

        if phone_number and str(citation.get("phone_number", "")).strip() != phone_number:
            errors.append({
                "citation_id": citation_id,
                "reason": "Citation candidate scope mismatch"
            })
            continue

        source = evidence_map.get(chunk_id)

        if source is None:
            errors.append({
                "citation_id": citation_id,
                "reason": "Referenced evidence chunk was not supplied"
            })
            continue

        citation_candidate = str(citation.get("candidate_id", "")).strip()
        source_candidate = str(source.get("candidate_id", "")).strip()
        if citation_candidate and source_candidate != citation_candidate:
            errors.append({
                "citation_id": citation_id,
                "reason": "Citation and evidence candidate_id mismatch"
            })
            continue

        if candidate_id and str(source.get("candidate_id", "")).strip() != candidate_id:
            errors.append({
                "citation_id": citation_id,
                "reason": "Evidence candidate_id mismatch"
            })
            continue

        if phone_number and str(source.get("phone_number", "")).strip() != phone_number:
            errors.append({
                "citation_id": citation_id,
                "reason": "Evidence candidate scope mismatch"
            })
            continue

        if str(source.get("resume_id", "")) != str(
            citation.get("resume_id", "")
        ):
            errors.append({
                "citation_id": citation_id,
                "reason": "Resume reference does not match evidence"
            })
            continue

        citation_text = str(
            citation.get("source_text", "")
        ).strip()

        evidence_text = str(
            source.get("chunk_text", "")
        ).strip()

        if not citation_text or citation_text != evidence_text:
            errors.append({
                "citation_id": citation_id,
                "reason": "Citation text does not match retrieved evidence"
            })
            continue

        valid_citations.append(citation_id)

    return {
        "valid": len(errors) == 0,
        "valid_citation_ids": valid_citations,
        "errors": errors
    }
