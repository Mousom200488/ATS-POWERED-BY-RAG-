from typing import Any

from pydantic import BaseModel, Field


class CandidateSearchRequest(BaseModel):
    question: str = Field(min_length=2, max_length=2000)
    top_k: int = Field(default=5, ge=1, le=5)


class CandidateComparisonRequest(CandidateSearchRequest):
    candidate_ids: list[str] = Field(min_length=2, max_length=100)


class CandidateSearchResponse(BaseModel):
    question: str
    count: int
    results: list[dict[str, Any]] = Field(default_factory=list)
    message: str | None = None
