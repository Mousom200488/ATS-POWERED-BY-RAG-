from typing import Any


def build_citations(
    chunks: list[dict[str, Any]]
) -> list[dict[str, Any]]:

    citations = []

    for index, chunk in enumerate(chunks, start=1):
        candidate_id = str(chunk.get("candidate_id", "")).strip()
        phone_number = str(
            chunk.get("phone_number", "")
        ).strip()

        if not candidate_id and not phone_number:
            raise ValueError(
                "Cannot create citation without candidate identity."
            )

        citations.append({
            "citation_id": f"C{index}",
            "candidate_id": candidate_id or None,
            "phone_number": phone_number,
            "resume_id": chunk.get("resume_id"),
            "chunk_id": chunk.get("chunk_id"),
            "chunk_index": chunk.get("chunk_index"),
            "section_name": chunk.get("section_name"),
            "original_filename": chunk.get("original_filename"),
            "source_text": chunk.get("chunk_text"),
        })

    return citations
