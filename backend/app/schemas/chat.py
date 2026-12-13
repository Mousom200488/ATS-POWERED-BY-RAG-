from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field, model_validator


class ChatRequest(BaseModel):
    question: str = Field(min_length=2, max_length=5000)
    candidate_id: str | None = Field(default=None, min_length=1, max_length=64)
    phone_number: str | None = Field(default=None, min_length=3, max_length=30)
    resume_id: UUID | None = None

    @model_validator(mode="after")
    def require_candidate_scope(self):
        if not self.candidate_id and not self.phone_number:
            raise ValueError("candidate_id or phone_number is required")
        return self


class ChatResponse(BaseModel):
    answer: str
    category: str
    grounded: bool = False
    decision: str = "not_run"
    citations: list[dict[str, Any]] = Field(default_factory=list)
