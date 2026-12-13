import re
from typing import Any


CITATION_PATTERN = re.compile(r"\[(C\d+)\]")


def extract_citation_ids(text: str) -> list[str]:
    """Extract unique citation references such as [C1] and [C2]."""
    return list(dict.fromkeys(CITATION_PATTERN.findall(text)))


def validate_citations(
    answer: str,
    citations: list[dict[str, Any]],
    phone_number: str | None,
    candidate_id: str | None = None,
) -> dict[str, Any]:
    answer_ids = extract_citation_ids(answer)
    errors = []
    valid_ids = []
    citation_map = {}

    for citation in citations:
        citation_id = str(citation.get("citation_id", "")).strip()

        if not citation_id:
            errors.append({
                "citation_id": None,
                "reason": "Citation ID is missing",
            })
            continue

        if citation_id in citation_map:
            errors.append({
                "citation_id": citation_id,
                "reason": "Duplicate citation ID",
            })
            continue

        citation_map[citation_id] = citation

    for citation_id in answer_ids:
        citation = citation_map.get(citation_id)

        if citation is None:
            errors.append({
                "citation_id": citation_id,
                "reason": "Citation does not exist in supplied evidence",
            })
            continue

        citation_phone = str(citation.get("phone_number", "")).strip()
        citation_candidate = str(citation.get("candidate_id", "")).strip()

        if candidate_id and citation_candidate != candidate_id:
            errors.append({
                "citation_id": citation_id,
                "reason": "Citation candidate_id mismatch",
            })
            continue

        if phone_number and citation_phone != phone_number:
            errors.append({
                "citation_id": citation_id,
                "reason": "Citation candidate scope mismatch",
            })
            continue

        if not citation.get("resume_id"):
            errors.append({
                "citation_id": citation_id,
                "reason": "Resume reference is missing",
            })
            continue

        if not citation.get("chunk_id"):
            errors.append({
                "citation_id": citation_id,
                "reason": "Chunk reference is missing",
            })
            continue

        valid_ids.append(citation_id)

    return {
        "valid": len(errors) == 0,
        "answer_citation_ids": answer_ids,
        "valid_citation_ids": valid_ids,
        "errors": errors,
    }
