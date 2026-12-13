import httpx

from fastapi import APIRouter, HTTPException

from app.schemas.search import (
    CandidateComparisonRequest,
    CandidateSearchRequest,
    CandidateSearchResponse,
)
from app.services.rag_orchestrator import search_candidates


router = APIRouter(prefix="/search", tags=["Candidate Search"])


async def _search(question: str, top_k: int, candidate_ids: list[str] | None = None):
    try:
        return await search_candidates(
            question=question,
            candidate_ids=candidate_ids,
            top_k=top_k,
        )
    except httpx.HTTPStatusError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"A downstream search service returned HTTP {exc.response.status_code}",
        ) from exc
    except httpx.RequestError as exc:
        raise HTTPException(
            status_code=503,
            detail="A downstream search service is unavailable",
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/candidates", response_model=CandidateSearchResponse)
async def global_candidate_search(payload: CandidateSearchRequest):
    return await _search(payload.question, payload.top_k)


@router.post("/compare", response_model=CandidateSearchResponse)
async def compare_candidates(payload: CandidateComparisonRequest):
    return await _search(payload.question, len(payload.candidate_ids), payload.candidate_ids)


@router.post("/rank", response_model=CandidateSearchResponse)
async def rank_candidates(payload: CandidateSearchRequest):
    return await _search(payload.question, payload.top_k)