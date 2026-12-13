from uuid import UUID

from sqlalchemy.orm import Session

from app.models.candidate import Candidate
from app.models.resume import Resume


def find_candidate(
    db: Session,
    candidate_id: str | None = None,
    phone_number: str | None = None,
) -> Candidate | None:
    query = db.query(Candidate)
    if candidate_id:
        query = query.filter(Candidate.candidate_id == candidate_id)
    if phone_number:
        query = query.filter(Candidate.phone_number == phone_number)
    return query.first()


def latest_completed_resume(
    db: Session,
    candidate_id: str,
    resume_id: UUID | None = None,
) -> Resume | None:
    query = db.query(Resume).filter(
        Resume.candidate_id == candidate_id,
        Resume.processing_status == "COMPLETED",
    )
    if resume_id:
        query = query.filter(Resume.resume_id == resume_id)
    return (
        query
        .order_by(
            Resume.processed_at.desc().nullslast(),
            Resume.uploaded_at.desc(),
        )
        .first()
    )