
import re
import hashlib
from typing import Any


def normalize_text(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"\s+", " ", text)
    return text


def content_hash(text: str) -> str:
    normalized = normalize_text(text)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def deduplicate_chunks(
    chunks: list[dict[str, Any]]
) -> list[dict[str, Any]]:

    seen_ids = set()
    seen_hashes = set()
    unique_chunks = []

    for chunk in chunks:
        chunk_id = str(chunk.get("chunk_id", "")).strip()
        chunk_text = str(chunk.get("chunk_text", "")).strip()

        if not chunk_text:
            continue

        text_hash = content_hash(chunk_text)

        if chunk_id and chunk_id in seen_ids:
            continue

        if text_hash in seen_hashes:
            continue

        if chunk_id:
            seen_ids.add(chunk_id)

        seen_hashes.add(text_hash)
        unique_chunks.append(chunk)

    return unique_chunks
