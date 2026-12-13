
import re
import logging

from fastapi import FastAPI, HTTPException

from app.config import (
    TARGET_CHUNK_SIZE,
    CHUNK_OVERLAP,
    MIN_CHUNK_SIZE,
    MAX_CHUNK_SIZE,
)

from app.schemas import (
    ChunkRequest,
    ChunkResponse,
    ChunkMetadata,
    ChunkBatchResponse,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="ATS Chunking Engine",
    version="2.0.0",
)

CHUNK_SIZE = max(
    MIN_CHUNK_SIZE,
    min(TARGET_CHUNK_SIZE, MAX_CHUNK_SIZE),
)

OVERLAP = CHUNK_OVERLAP

CHUNKING_VERSION = "2.0.0"
TOKENIZER_NAME = "whitespace-estimate"


if OVERLAP >= CHUNK_SIZE:
    raise ValueError("CHUNK_OVERLAP must be smaller than CHUNK_SIZE")


def estimate_tokens(text: str) -> int:
    return max(1, len(text.split()))


def detect_section(text: str) -> str:
    patterns = {
        "SUMMARY": r"(professional summary|summary|profile)",
        "EXPERIENCE": r"(experience|employment history|work history)",
        "SKILLS": r"(skills|technical skills|competencies)",
        "EDUCATION": r"(education|academic background)",
        "CERTIFICATIONS": r"(certifications|certificates)",
        "PROJECTS": r"(projects|key projects)",
    }

    first_lines = "\n".join(text.splitlines()[:5]).lower()

    for section, pattern in patterns.items():
        if re.search(pattern, first_lines):
            return section

    return "GENERAL"


def split_text_with_offsets(text: str) -> list[dict]:
    token_spans = list(re.finditer(r"\S+", text))
    chunks = []
    token_start = 0

    while token_start < len(token_spans):
        token_end = min(token_start + CHUNK_SIZE, len(token_spans))
        start_offset = token_spans[token_start].start()
        end_offset = token_spans[token_end - 1].end()
        content = text[start_offset:end_offset]

        chunks.append({
            "content": content,
            "start_offset": start_offset,
            "end_offset": end_offset,
        })

        if token_end == len(token_spans):
            break

        token_start = max(token_end - OVERLAP, token_start + 1)

    return chunks


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "service": "chunking-engine",
        "version": CHUNKING_VERSION,
        "chunk_size": CHUNK_SIZE,
        "chunk_overlap": OVERLAP,
    }


@app.post(
    "/api/v1/chunk",
    response_model=ChunkBatchResponse,
)
async def chunk_document(request: ChunkRequest):
    try:
        pieces = split_text_with_offsets(request.document_text)

        output = []

        for index, piece in enumerate(pieces):
            content = piece["content"]

            metadata = ChunkMetadata(
                phone_number=request.metadata.phone_number,
                resume_id=request.metadata.resume_id,
                candidate_id=request.metadata.candidate_id,
                chunk_index=index,
                section=detect_section(content),
                file_name=request.metadata.file_name,
                token_count=estimate_tokens(content),
                start_offset=piece["start_offset"],
                end_offset=piece["end_offset"],
            )

            output.append(
                ChunkResponse(
                    content=content,
                    metadata=metadata,
                )
            )

        return ChunkBatchResponse(
            total_chunks=len(output),
            chunking_version=CHUNKING_VERSION,
            tokenizer_name=TOKENIZER_NAME,
            chunks=output,
        )

    except Exception as exc:
        logger.exception("Chunking failed")

        raise HTTPException(
            status_code=500,
            detail=f"Chunking failed: {str(exc)}",
        ) from exc
