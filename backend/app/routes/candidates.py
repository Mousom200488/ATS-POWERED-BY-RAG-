
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.candidate import Candidate
from app.models.resume import Resume
from app.models.resume_chunk import ResumeChunk
from app.schemas.candidate import (
    CandidateCreate,
    CandidateUpdate,
    CandidateResponse,
    CandidateSummaryResponse,
)
from app.schemas.resume import CandidateProfileResponse, ResumeDetail, ResumeSummary
from app.services.resume_scoring import score_resume_text


router = APIRouter(
    prefix="/candidates",
    tags=["Candidates"],
)


@router.get("/resume-scores")
def list_completed_resume_scores(
    db: Session = Depends(get_db),
):
    rows = (
        db.query(Resume, Candidate)
        .join(Candidate, Candidate.candidate_id == Resume.candidate_id)
        .filter(Resume.processing_status == "COMPLETED")
        .order_by(Resume.uploaded_at.desc())
        .all()
    )
    items = []
    for resume, candidate in rows:
        items.append({
            "candidate_id": candidate.candidate_id,
            "candidate_name": " ".join(
                part for part in (candidate.first_name, candidate.last_name) if part
            ) or "Candidate",
            "phone_number": candidate.phone_number,
            "resume_id": str(resume.resume_id),
            "original_filename": resume.original_filename,
            "uploaded_at": resume.uploaded_at.isoformat() if resume.uploaded_at else None,
            **score_resume_text(resume.extracted_text),
        })
    return {"count": len(items), "items": items}


@router.get("/id/{candidate_id}", response_model=CandidateProfileResponse)
def get_candidate_profile(
    candidate_id: str,
    db: Session = Depends(get_db),
):
    candidate = (
        db.query(Candidate)
        .filter(Candidate.candidate_id == candidate_id)
        .first()
    )
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")

    resumes = (
        db.query(Resume)
        .filter(Resume.candidate_id == candidate_id)
        .order_by(Resume.uploaded_at.desc())
        .all()
    )
    return CandidateProfileResponse(
        candidate=candidate,
        resumes=[ResumeSummary.model_validate(resume) for resume in resumes],
    )


@router.get("/id/{candidate_id}/resumes/{resume_id}/score")
def score_candidate_resume(
    candidate_id: str,
    resume_id: UUID,
    db: Session = Depends(get_db),
):
    resume = (
        db.query(Resume)
        .filter(
            Resume.candidate_id == candidate_id,
            Resume.resume_id == resume_id,
        )
        .first()
    )
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found for candidate")
    if resume.processing_status != "COMPLETED":
        raise HTTPException(
            status_code=409,
            detail="Only completed resumes can be scored",
        )

    candidate = db.query(Candidate).filter(
        Candidate.candidate_id == candidate_id
    ).first()
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")

    return {
        "candidate_id": candidate.candidate_id,
        "candidate_name": " ".join(
            part for part in (candidate.first_name, candidate.last_name) if part
        ) or "Candidate",
        "phone_number": candidate.phone_number,
        "resume_id": str(resume.resume_id),
        "original_filename": resume.original_filename,
        "uploaded_at": resume.uploaded_at.isoformat() if resume.uploaded_at else None,
        **score_resume_text(resume.extracted_text),
    }


@router.get(
    "/id/{candidate_id}/resumes/{resume_id}",
    response_model=ResumeDetail,
)
def get_candidate_resume(
    candidate_id: str,
    resume_id: UUID,
    db: Session = Depends(get_db),
):
    resume = (
        db.query(Resume)
        .filter(
            Resume.candidate_id == candidate_id,
            Resume.resume_id == resume_id,
        )
        .first()
    )
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found for candidate")

    chunk_count = db.query(ResumeChunk).filter(
        ResumeChunk.resume_id == resume.resume_id
    ).count()
    return ResumeDetail(
        resume_id=resume.resume_id,
        candidate_id=resume.candidate_id,
        original_filename=resume.original_filename,
        file_extension=resume.file_extension,
        processing_status=resume.processing_status,
        processing_error=resume.processing_error,
        uploaded_at=resume.uploaded_at,
        processed_at=resume.processed_at,
        mime_type=resume.mime_type,
        file_size_bytes=resume.file_size_bytes,
        checksum_sha256=resume.checksum_sha256,
        extracted_text=resume.extracted_text,
        parser_version=resume.parser_version,
        chunk_count=chunk_count,
    )


@router.get("/id/{candidate_id}/summary", response_model=CandidateSummaryResponse)
def get_candidate_summary(
    candidate_id: str,
    db: Session = Depends(get_db),
):
    candidate = (
        db.query(Candidate)
        .filter(Candidate.candidate_id == candidate_id)
        .first()
    )
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")

    return CandidateSummaryResponse.model_validate(candidate, from_attributes=True)


@router.post(
    "/",
    response_model=CandidateResponse,
    status_code=201,
)
def create_candidate(
    payload: CandidateCreate,
    db: Session = Depends(get_db),
):
    # Check duplicate phone number
    existing_phone = (
        db.query(Candidate)
        .filter(Candidate.phone_number == payload.phone_number)
        .first()
    )

    if existing_phone:
        raise HTTPException(
            status_code=409,
            detail="Candidate phone number already exists",
        )

    # Check duplicate email, if supplied
    if payload.email:
        existing_email = (
            db.query(Candidate)
            .filter(
                func.lower(Candidate.email)
                == payload.email.lower()
            )
            .first()
        )

        if existing_email:
            raise HTTPException(
                status_code=409,
                detail="Candidate email already exists",
            )

    candidate = Candidate(**payload.model_dump())

    try:
        db.add(candidate)
        db.commit()
        db.refresh(candidate)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Candidate already exists or violates a database constraint",
        )

    return candidate


@router.get(
    "/",
    response_model=list[CandidateResponse],
)
def list_candidates(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return (
        db.query(Candidate)
        .order_by(Candidate.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


@router.get(
    "/{phone_number}",
    response_model=CandidateResponse,
)
def get_candidate(
    phone_number: str,
    db: Session = Depends(get_db),
):
    candidate = (
        db.query(Candidate)
        .filter(Candidate.phone_number == phone_number)
        .first()
    )

    if not candidate:
        raise HTTPException(
            status_code=404,
            detail="Candidate not found",
        )

    return candidate


@router.patch(
    "/{phone_number}",
    response_model=CandidateResponse,
)
def update_candidate(
    phone_number: str,
    payload: CandidateUpdate,
    db: Session = Depends(get_db),
):
    candidate = (
        db.query(Candidate)
        .filter(Candidate.phone_number == phone_number)
        .first()
    )

    if not candidate:
        raise HTTPException(
            status_code=404,
            detail="Candidate not found",
        )

    update_data = payload.model_dump(exclude_unset=True)

    # Prevent an explicit null email from causing an issue.
    # A null email is allowed by the database.
    new_email = update_data.get("email")

    if new_email is not None:
        existing_email = (
            db.query(Candidate)
            .filter(
                func.lower(Candidate.email) == new_email.lower(),
                Candidate.phone_number != phone_number,
            )
            .first()
        )

        if existing_email:
            raise HTTPException(
                status_code=409,
                detail="Email address is already assigned to another candidate",
            )

    for field, value in update_data.items():
        setattr(candidate, field, value)

    try:
        db.commit()
        db.refresh(candidate)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Candidate update violates a database constraint",
        )

    return candidate
