
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class ResumeMetadata(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    phone_number: str = Field(..., min_length=7, max_length=30)
    resume_id: str = Field(..., min_length=1, max_length=36)
    candidate_id: Optional[str] = Field(default=None, min_length=1, max_length=64)
    file_name: Optional[str] = None


class ChunkRequest(BaseModel):
    document_text: str = Field(..., min_length=1)
    metadata: ResumeMetadata


class ChunkMetadata(BaseModel):
    phone_number: str
    resume_id: str
    candidate_id: Optional[str] = None
    chunk_index: int
    section: str
    file_name: Optional[str] = None
    token_count: int
    start_offset: Optional[int] = None
    end_offset: Optional[int] = None


class ChunkResponse(BaseModel):
    content: str
    metadata: ChunkMetadata


class ChunkBatchResponse(BaseModel):
    total_chunks: int
    chunking_version: str = "2.0.0"
    tokenizer_name: str = "whitespace-estimate"
    chunks: list[ChunkResponse]
