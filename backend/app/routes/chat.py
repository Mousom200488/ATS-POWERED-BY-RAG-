import httpx

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.candidate_queries import find_candidate, latest_completed_resume
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.rag_orchestrator import ask_rag
from app.services.question_catalog import get_question_catalog


router = APIRouter(
    prefix="/chat",
    tags=["Recruiter AI Chat"]
)



@router.get("/questions")
async def recruiter_question_catalog():
    return {"categories": get_question_catalog(), "total": 25}


@router.post("/", response_model=ChatResponse)
async def recruiter_chat(
    payload: ChatRequest,
    db: Session = Depends(get_db),
):

    candidate = find_candidate(
        db,
        candidate_id=payload.candidate_id,
        phone_number=payload.phone_number,
    )

    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")

    resume = latest_completed_resume(
        db,
        candidate_id=candidate.candidate_id,
        resume_id=payload.resume_id,
    )

    if not resume:
        return ChatResponse(
            answer=(
                "No completed resume is available for this candidate. "
                "Upload or select a completed resume before asking a question."
            ),
            category="candidate_resume",
            grounded=False,
            decision="no_evidence",
            citations=[],
        )

    try:
        result = await ask_rag(
            question=payload.question,
            candidate_id=candidate.candidate_id,
            phone_number=candidate.phone_number,
            resume_id=str(resume.resume_id),
        )

        return ChatResponse(**result)

    except httpx.HTTPStatusError as exc:
        status_code = exc.response.status_code

        print(
            "RAG downstream HTTP error:",
            status_code,
            str(exc.request.url),
            exc.response.text[:2000]
        )

        raise HTTPException(
            status_code=502,
            detail=f"A downstream RAG service returned HTTP {status_code}"
        ) from exc

    except httpx.RequestError as exc:
        print("RAG downstream connection error:", repr(exc))

        raise HTTPException(
            status_code=503,
            detail="A downstream RAG service is unavailable"
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        ) from exc
