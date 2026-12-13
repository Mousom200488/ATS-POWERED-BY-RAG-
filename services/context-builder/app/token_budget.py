
from typing import Any


def estimate_tokens(text: str) -> int:
    """
    Approximate token count.
    Assumption: approximately 4 characters per token.

    This is a budgeting estimate, not an exact Qwen tokenizer count.
    """

    return max(1, (len(text) + 3) // 4)


def apply_token_budget(
    chunks: list[dict[str, Any]],
    max_tokens: int = 3000,
) -> tuple[list[dict[str, Any]], int]:

    selected_chunks = []
    used_tokens = 0

    for chunk in chunks:
        text = str(chunk.get("chunk_text", "")).strip()

        if not text:
            continue

        chunk_tokens = estimate_tokens(text)

        if used_tokens + chunk_tokens > max_tokens:
            continue

        selected_chunks.append(chunk)
        used_tokens += chunk_tokens

    return selected_chunks, used_tokens
