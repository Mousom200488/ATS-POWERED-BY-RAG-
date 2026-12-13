
from sqlalchemy import (
    Column,
    String,
    Text,
    Numeric,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    Index,
    text,
    func,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB

from app.database import Base


class Application(Base):
    __tablename__ = "applications"

    application_id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )

    # Candidate reference
    phone_number = Column(
        String(30),
        ForeignKey("candidates.phone_number"),
        nullable=False,
    )

    # Job reference
    job_id = Column(
        UUID(as_uuid=True),
        ForeignKey("jobs.job_id"),
        nullable=False,
    )

    # Optional resume reference
    resume_id = Column(
        UUID(as_uuid=True),
        ForeignKey("resumes.resume_id", ondelete="SET NULL"),
        nullable=True,
    )

    application_status = Column(
        String(30),
        nullable=False,
        server_default=text("'APPLIED'"),
    )

    match_score = Column(
        Numeric(5, 2),
        nullable=True,
    )

    match_explanation = Column(
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
    )

    assigned_recruiter_id = Column(
        UUID(as_uuid=True),
        ForeignKey("ats_users.user_id"),
        nullable=True,
    )

    recruiter_notes = Column(Text, nullable=True)

    applied_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    last_status_changed_at = Column(
        DateTime(timezone=True),
        nullable=True,
    )

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    __table_args__ = (
        UniqueConstraint(
            "phone_number",
            "job_id",
            name="uq_candidate_job",
        ),
        Index("idx_applications_candidate", "phone_number"),
        Index("idx_applications_job", "job_id"),
        Index("idx_applications_status", "application_status"),
    )

    def __repr__(self):
        return (
            f"<Application("
            f"application_id={self.application_id}, "
            f"phone_number={self.phone_number}, "
            f"job_id={self.job_id}"
            f")>"
        )
