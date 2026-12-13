import re
from typing import Any


STOPWORDS = {
    "the", "a", "an", "is", "are", "was", "were",
    "has", "have", "had", "with", "and", "or",
    "of", "in", "on", "at", "to", "for", "from",
    "this", "that", "these", "those", "it", "its",
    "their", "they", "he", "she", "his", "her",
    "candidate", "experience", "experienced",
    "demonstrates", "shows", "indicates",
    "according", "evidence", "source", "infrastructure", "automation",
    "tools", "tool", "listed",
    "lists", "explicitly", "services", "service", "resume"
}
SECTION_HEADINGS = {
    "candidate overview", "skills and evidence", "evidence gaps",
    "recruiter recommendation", "education", "certifications",
}
NUMBER_PATTERN = re.compile(r"\b\d+(?:\.\d+)?%?\b")


def tokenize(text: str) -> set[str]:
    words = re.findall(r"[a-zA-Z0-9+#.]+", text.lower())
    return {
        word for word in words
        if len(word) > 1 and word not in STOPWORDS
    }


def split_claims(answer: str) -> list[str]:
    """
    Split answer into sentence-like claims.
    Keep citation markers attached to their preceding claims.
    """
    parts = re.split(
        r"(?<=[.!?])\s+(?!\[C\d+\])|\n+",
        answer
    )
    return [
        part.strip()
        for part in parts
        if part.strip()
    ]


def validate_claims(
    answer: str,
    citations: list[dict[str, Any]],
    min_overlap: float = 0.40,
) -> dict[str, Any]:
    citation_map = {
        str(item.get("citation_id")): item
        for item in citations
        if item.get("citation_id")
    }

    claims = []

    for sentence in split_claims(answer):
        citation_ids = re.findall(r"\[(C\d+)\]", sentence)
        clean_claim = re.sub(r"\[C\d+\]", "", sentence).strip()
        clean_claim = re.sub(r"^[\s>*#-]+", "", clean_claim)
        clean_claim = re.sub(r"^\d+[.)]\s*", "", clean_claim)

        if not clean_claim or clean_claim.rstrip(":").strip().lower() in SECTION_HEADINGS:
            continue

        if not citation_ids:
            claims.append({
                "claim": clean_claim,
                "status": "uncited",
                "support_score": 0.0,
                "citations": []
            })
            continue

        claim_tokens = tokenize(clean_claim)

        if not claim_tokens:
            claims.append({
                "claim": clean_claim,
                "status": "review",
                "support_score": 0.0,
                "citations": citation_ids
            })
            continue

        cited_tokens = set()
        cited_numbers = set()

        for citation_id in citation_ids:
            citation = citation_map.get(citation_id)
            if citation is None:
                continue

            source_text = str(citation.get("source_text", ""))
            cited_tokens.update(tokenize(source_text))
            cited_numbers.update(NUMBER_PATTERN.findall(source_text))

        overlap = len(claim_tokens.intersection(cited_tokens))
        support_score = overlap / len(claim_tokens) if claim_tokens else 0.0
        claim_numbers = set(NUMBER_PATTERN.findall(clean_claim))
        unsupported_numbers = sorted(claim_numbers - cited_numbers)
        supported = (
            (support_score >= min_overlap or (len(claim_tokens) == 1 and overlap == 1))
            and not unsupported_numbers
        )
        status = "supported" if supported else "review"

        claims.append({
            "claim": clean_claim,
            "status": status,
            "support_score": round(support_score, 3),
            "unsupported_numbers": unsupported_numbers,
            "citations": citation_ids
        })

    unsupported_count = sum(
        1 for claim in claims if claim["status"] == "uncited"
    )
    review_count = sum(
        1 for claim in claims if claim["status"] == "review"
    )

    return {
        "claims": claims,
        "total_claims": len(claims),
        "unsupported_count": unsupported_count,
        "review_count": review_count,
        "all_claims_supported": (
            len(claims) > 0
            and unsupported_count == 0
            and review_count == 0
        )
    }
