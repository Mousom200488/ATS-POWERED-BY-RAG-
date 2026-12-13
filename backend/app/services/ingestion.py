
import hashlib
import logging
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

import httpx
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.config import settings
from app.models.resume import Resume
from app.models.resume_chunk import ResumeChunk
from app.models.chunk_embedding import ChunkEmbedding
from app.models.candidate import Candidate
from app.services.candidate_extractor import extract_candidate_profile
from app.services.profile_mapper import apply_extracted_profile

logger = logging.getLogger(__name__)

EXPECTED_EMBEDDING_DIMENSION = settings.EMBEDDING_DIMENSION


async def process_resume(
    db: Session,
    file_path: str,
    filename: str,
    phone_number: str,
    resume_id: UUID,
    candidate_id: str,
) -> dict:

    path = Path(file_path)

    try:
        if not path.exists():
            raise FileNotFoundError(
                f"Resume file not found: {file_path}"
            )

        # -------------------------------------------------
        # 1. Verify resume record
        # -------------------------------------------------

        resume = (
            db.query(Resume)
            .filter(
                Resume.resume_id == resume_id,
                Resume.phone_number == phone_number,
                Resume.candidate_id == candidate_id,
            )
            .first()
        )

        if not resume:
            raise ValueError("Resume record not found")

        # End the read transaction before external HTTP calls.
        db.rollback()

        timeout = httpx.Timeout(
            settings.HTTP_TIMEOUT_SECONDS,
            connect=settings.HTTP_CONNECT_TIMEOUT_SECONDS,
        )

        async with httpx.AsyncClient(timeout=timeout) as client:

            # -------------------------------------------------
            # 2. Document parsing
            # -------------------------------------------------

            with path.open("rb") as document:
                parser_response = await client.post(
                    f"{settings.DOCUMENT_PARSER_URL}/parse",
                    files={
                        "file": (
                            filename,
                            document,
                            "application/octet-stream",
                        )
                    },
                    data={
                        "document_id": str(resume_id),
                        "phone_number": phone_number,
                    },
                )

            parser_response.raise_for_status()
            parsed = parser_response.json()

            extracted_text = parsed.get("extracted_text")

            if parsed.get("document_id") != str(resume_id):
                raise ValueError("Document parser returned a different document_id")

            if parsed.get("phone_number") != phone_number:
                raise ValueError("Document parser returned a different phone_number")

            if not extracted_text or not extracted_text.strip():
                raise ValueError(
                    "Document parser returned empty extracted text"
                )

            extracted_profile = extract_candidate_profile(extracted_text)

            parser_version = parsed.get("parser_version")

            # -------------------------------------------------
            # 3. Chunking
            # -------------------------------------------------

            chunk_response = await client.post(
                f"{settings.CHUNKING_SERVICE_URL}/api/v1/chunk",
                json={
                    "document_text": extracted_text,
                    "metadata": {
                        "candidate_id": candidate_id,
                        "phone_number": phone_number,
                        "resume_id": str(resume_id),
                        "file_name": filename,
                    },
                },
            )

            chunk_response.raise_for_status()
            chunk_result = chunk_response.json()

            chunks = chunk_result.get("chunks", [])

            if not chunks:
                raise ValueError(
                    "Chunking service returned zero chunks"
                )

            prepared_chunks = []

            for item in chunks:
                content = item.get("content")
                metadata = item.get("metadata", {})

                if not content or not content.strip():
                    raise ValueError(
                        "Chunking service returned an empty chunk"
                    )

                if metadata.get("resume_id") != str(resume_id):
                    raise ValueError(
                        "Chunk resume_id does not match requested resume"
                    )

                if metadata.get("candidate_id") != candidate_id:
                    raise ValueError(
                        "Chunk candidate_id does not match requested candidate"
                    )

                if metadata.get("phone_number") != phone_number:
                    raise ValueError(
                        "Chunk phone_number does not match candidate"
                    )

                if metadata.get("chunk_index") is None:
                    raise ValueError(
                        "Chunk metadata is missing chunk_index"
                    )

                if metadata.get("token_count", 0) <= 0:
                    raise ValueError(
                        "Chunk token_count must be greater than zero"
                    )

                content_hash = hashlib.sha256(
                    content.encode("utf-8")
                ).hexdigest()

                prepared_chunks.append({
                    "content": content,
                    "metadata": metadata,
                    "content_hash": content_hash,
                })

            # -------------------------------------------------
            # 4. Generate embeddings
            # -------------------------------------------------

            embedding_response = await client.post(
                f"{settings.EMBEDDING_SERVICE_URL}/embed/batch",
                json={
                    "texts": [
                        item["content"]
                        for item in prepared_chunks
                    ]
                },
            )

            embedding_response.raise_for_status()
            embedding_result = embedding_response.json()

            embeddings = embedding_result.get("embeddings", [])
            dimensions = embedding_result.get("dimensions")
            total_embeddings = embedding_result.get(
                "total_embeddings"
            )

            if len(embeddings) != len(prepared_chunks):
                raise ValueError(
                    "Embedding count does not match chunk count"
                )

            if total_embeddings != len(prepared_chunks):
                raise ValueError(
                    "Embedding service total_embeddings mismatch"
                )

            if dimensions != EXPECTED_EMBEDDING_DIMENSION:
                raise ValueError(
                    f"Expected {EXPECTED_EMBEDDING_DIMENSION} dimensions; "
                    f"received {dimensions}"
                )

            model_name = embedding_result.get(
                "model",
                settings.EMBEDDING_MODEL,
            )

            if not model_name:
                raise ValueError(
                    "Embedding service did not return a model name"
                )

            # -------------------------------------------------
            # 5. Validate all vectors before database writes
            # -------------------------------------------------

            for index, vector in enumerate(embeddings):

                if len(vector) != EXPECTED_EMBEDDING_DIMENSION:
                    raise ValueError(
                        f"Invalid embedding dimension for chunk {index}"
                    )

                if not all(
                    isinstance(value, (int, float))
                    for value in vector
                ):
                    raise ValueError(
                        f"Embedding contains non-numeric values at index {index}"
                    )

            # -------------------------------------------------
            # 6. Persist chunks and embeddings transactionally
            # -------------------------------------------------

            resume = (
                db.query(Resume)
                .filter(
                    Resume.resume_id == resume_id,
                    Resume.phone_number == phone_number,
                    Resume.candidate_id == candidate_id,
                )
                .first()
            )

            if not resume:
                raise ValueError(
                    "Resume record disappeared before persistence"
                )

            candidate = (
                db.query(Candidate)
                .filter(
                    Candidate.candidate_id == candidate_id,
                    Candidate.phone_number == phone_number,
                )
                .first()
            )

            if not candidate:
                raise ValueError("Candidate record disappeared before persistence")

            # Existing embeddings are removed through the database
            # foreign key ON DELETE CASCADE when old chunks are deleted.
            db.query(ResumeChunk).filter(
                ResumeChunk.resume_id == resume_id
            ).delete(synchronize_session=False)

            persisted_chunks = []

            for item in prepared_chunks:

                metadata = item["metadata"]

                chunk = ResumeChunk(
                    resume_id=resume_id,
                    candidate_id=candidate_id,
                    chunk_index=metadata["chunk_index"],
                    chunk_text=item["content"],
                    token_count=metadata["token_count"],
                    section_name=metadata.get("section"),
                    start_offset=metadata.get("start_offset"),
                    end_offset=metadata.get("end_offset"),
                    chunk_metadata=metadata,
                    chunking_version=chunk_result.get(
                        "chunking_version"
                    ),
                    tokenizer_name=chunk_result.get(
                        "tokenizer_name"
                    ),
                    content_hash=item["content_hash"],
                )

                db.add(chunk)
                db.flush()

                persisted_chunks.append(chunk)

            for chunk, vector in zip(
                persisted_chunks,
                embeddings,
            ):

                embedding = ChunkEmbedding(
                    chunk_id=chunk.chunk_id,
                    model_name=model_name,
                    model_version=None,
                    embedding=vector,
                    embedding_dimension=EXPECTED_EMBEDDING_DIMENSION,
                )

                db.add(embedding)

            # -------------------------------------------------
            # 7. Update resume status
            # -------------------------------------------------

            resume.extracted_text = extracted_text
            resume.parser_version = parser_version
            resume.processing_status = "COMPLETED"
            resume.processing_error = None
            resume.processed_at = datetime.now(timezone.utc)

            email_available = True
            if extracted_profile["email"] and not candidate.email:
                email_in_use = (
                    db.query(Candidate)
                    .filter(
                        func.lower(Candidate.email) == extracted_profile["email"].lower(),
                        Candidate.candidate_id != candidate_id,
                    )
                    .first()
                )
                email_available = not email_in_use

            apply_extracted_profile(
                candidate=candidate,
                extracted=extracted_profile,
                resume_id=resume_id,
                filename=filename,
                email_available=email_available,
            )

            # A single commit persists the replacement chunks,
            # embeddings and completed status.
            db.commit()

            logger.info(
                "Resume ingestion completed: resume_id=%s chunks=%s",
                resume_id,
                len(persisted_chunks),
            )

            return {
                "status": "COMPLETED",
                "resume_id": str(resume_id),
                "phone_number": phone_number,
                "total_chunks": len(persisted_chunks),
                "total_embeddings": len(embeddings),
                "embedding_dimension": dimensions,
                "embedding_model": model_name,
                "chunking_version": chunk_result.get(
                    "chunking_version"
                ),
            }

    except Exception as exc:

        db.rollback()

        logger.exception(
            "Resume ingestion failed for resume_id=%s",
            resume_id,
        )

        try:
            failed_resume = (
                db.query(Resume)
                .filter(
                    Resume.resume_id == resume_id,
                    Resume.phone_number == phone_number,
                )
                .first()
            )

            if failed_resume:
                failed_resume.processing_status = "FAILED"
                failed_resume.processing_error = str(exc)[:4000]
                db.commit()

        except Exception:
            db.rollback()
            logger.exception(
                "Could not update FAILED status for resume_id=%s",
                resume_id,
            )

        raise
