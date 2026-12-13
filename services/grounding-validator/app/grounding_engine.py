
from typing import Any

from app.citation_validator import validate_citations
from app.evidence_validator import validate_evidence
from app.claim_validator import validate_claims


def validate_grounding(
    phone_number: str | None,
    answer: str,
    citations: list[dict[str, Any]],
    evidence: list[dict[str, Any]],
    candidate_id: str | None = None,
) -> dict[str, Any]:

    citation_result = validate_citations(
        answer=answer,
        citations=citations,
        phone_number=phone_number,
        candidate_id=candidate_id,
    )

    evidence_result = validate_evidence(
        citations=citations,
        evidence=evidence,
        phone_number=phone_number,
        candidate_id=candidate_id,
    )

    # Only assess claims against citations whose evidence
    # provenance checks have passed.
    valid_ids = set(evidence_result["valid_citation_ids"])

    verified_citations = [
        citation
        for citation in citations
        if str(citation.get("citation_id")) in valid_ids
    ]

    claim_result = validate_claims(
        answer=answer,
        citations=verified_citations,
    )

    # Invalid citations or evidence result in rejection.
    if not citation_result["valid"] or not evidence_result["valid"]:
        decision = "reject"

    # Uncited or weakly supported claims require review.
    elif not claim_result["all_claims_supported"]:
        decision = "review"

    else:
        decision = "accept"

    return {
        "decision": decision,
        "grounded": decision == "accept",
        "phone_number": phone_number,
        "candidate_id": candidate_id,
        "citation_validation": citation_result,
        "evidence_validation": evidence_result,
        "claim_validation": claim_result,
    }
