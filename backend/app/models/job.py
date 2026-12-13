import uuid

from sqlalchemy import (
    Column,
    String,
    Text,
    Numeric,
    DateTime,
    ForeignKey,
    Index,
    text,
    func,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB

from app.database import Base


class Job(Base):
    __tablename__ = "jobs"

    job_id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )

    job_title = Column(String(255), nullable=False)
    department = Column(String(150), nullable=True)
    location = Column(String(255), nullable=True)
    employment_type = Column(String(50), nullable=True)

    experience_min = Column(Numeric(5, 2), nullable=True)
    experience_max = Column(Numeric(5, 2), nullable=True)

    required_skills = Column(
        JSONB,
        nullable=False,
        server_default=text("'[]'::jsonb"),
    )

    job_description = Column(Text, nullable=True)

    job_status = Column(
        String(30),
        nullable=False,
        server_default=text("'OPEN'"),
    )

    created_by = Column(
        UUID(as_uuid=True),
        ForeignKey("ats_users.user_id"),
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
        Index("idx_jobs_status", "job_status"),
    )