
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.context_selector import select_context
from app.deduplication import deduplicate_chunks
from app.token_budget import apply_token_budget
from app.citation_builder import build_citations
from app.prompt_builder import build_prompt


app = FastAPI(
    title="ATS Context Builder",
    description="Evidence selection, deduplication, token budgeting and prompt construction",
    version="1.1.0",
)


class ContextBuildRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    candidate_id: str | None = Field(default=None, min_length=1, max_length=64)
    phone_number: str | None = Field(default=None, min_length=3, max_length=30)
    query: str = Field(min_length=2, max_length=2000)

    chunks: list[dict[str, Any]] = Field(
        min_length=1,
        max_length=200,
    )

    max_chunks: int = Field(default=10, ge=1, le=50)
    max_tokens: int = Field(default=3000, ge=100, le=12000)
    min_score: float = Field(default=0.0, ge=0.0)

    @model_validator(mode="after")
    def require_candidate_scope(self):
        if not self.candidate_id and not self.phone_number:
            raise ValueError("candidate_id or phone_number is required")
        return self


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "context-builder",
        "version": "1.1.0",
    }


@app.post("/build-context")
def build_context(payload: ContextBuildRequest):

    try:
        # 1. Enforce candidate scope.
        # The backend must authenticate and authorize this scope.
        scoped_chunks = []
        for chunk in payload.chunks:
            if payload.candidate_id and str(chunk.get("candidate_id", "")).strip() != payload.candidate_id:
                continue
            if payload.phone_number and str(chunk.get("phone_number", "")).strip() != payload.phone_number:
                continue
            scoped_chunks.append(chunk)

        if not scoped_chunks:
            raise HTTPException(
                status_code=404,
                detail="No evidence found for the requested candidate",
            )

        # 2. Select relevant evidence.
        selected_chunks = select_context(
            chunks=scoped_chunks,
            max_chunks=payload.max_chunks,
            min_score=payload.min_score,
        )

        # 3. Remove duplicate evidence.
        unique_chunks = deduplicate_chunks(selected_chunks)

        # 4. Apply token budget.
        final_chunks, used_tokens = apply_token_budget(
            chunks=unique_chunks,
            max_tokens=payload.max_tokens,
        )

        if not final_chunks:
            raise HTTPException(
                status_code=422,
                detail="No evidence fits within the configured token budget",
            )

        # 5. Build citations.
        citations = build_citations(final_chunks)

        # 6. Build grounded prompt.
        prompts = build_prompt(
            query=payload.query,
            chunks=final_chunks,
            citations=citations,
        )

        return {
            "status": "success",
            "phone_number": payload.phone_number,
            "candidate_id": payload.candidate_id,
            "query": payload.query,
            "context": final_chunks,
            "context_count": len(final_chunks),
            "estimated_tokens": used_tokens,
            "citations": citations,
            "prompts": prompts,
        }

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Context construction failed",
        )
