
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ResumeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    resume_id: UUID
    candidate_id: str
    phone_number: str
    original_filename: str
    stored_filename: str
    storage_type: str
    storage_path: str
    file_extension: str
    mime_type: Optional[str] = None
    file_size_bytes: int
    checksum_sha256: Optional[str] = None
    processing_status: str
    processing_error: Optional[str] = None
    parser_version: Optional[str] = None
    uploaded_at: datetime
    processed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


class ResumeUploadResponse(BaseModel):
    success: bool
    message: str
    resume_id: UUID
    candidate_id: str
    phone_number: str
    processing_status: str
    total_chunks: int = 0
    total_embeddings: int = 0
    embedding_dimension: Optional[int] = None


class ResumeSummary(BaseModel):
    resume_id: UUID
    candidate_id: str
    original_filename: str
    file_extension: str
    processing_status: str
    processing_error: Optional[str] = None
    uploaded_at: datetime
    processed_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class ResumeDetail(ResumeSummary):
    mime_type: str
    file_size_bytes: int
    checksum_sha256: Optional[str] = None
    extracted_text: Optional[str] = None
    parser_version: Optional[str] = None
    chunk_count: int = 0


class CandidateProfileResponse(BaseModel):
    candidate: "CandidateResponse"
    resumes: list[ResumeSummary]


from app.schemas.candidate import CandidateResponse

CandidateProfileResponse.model_rebuild()
