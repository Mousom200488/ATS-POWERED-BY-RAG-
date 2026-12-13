from sqlalchemy import (
    Column,
    String,
    Numeric,
    DateTime,
    Index,
    text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB

from app.database import Base


class Candidate(Base):
    __tablename__ = "candidates"

    phone_number = Column(
        String(30),
        primary_key=True,
        nullable=False,
    )

    candidate_id = Column(
        String(64),
        nullable=False,
        unique=True,
        server_default=text("gen_random_uuid()::text"),
    )

    first_name = Column(String(100), nullable=True)
    last_name = Column(String(100), nullable=True)
    email = Column(String(255), nullable=True)
    location = Column(String(255), nullable=True)

    skills = Column(
        JSONB,
        nullable=False,
        server_default=text("'[]'::jsonb"),
    )

    profile_data = Column(
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
    )

    experience_years = Column(Numeric(5, 2), nullable=True)

    candidate_status = Column(
        String(30),
        nullable=False,
        server_default=text("'ACTIVE'"),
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
        Index(
            "uq_candidates_email",
            func.lower(email),
            unique=True,
            postgresql_where=email.isnot(None),
        ),
    )

    def __repr__(self):
        return (
            f"<Candidate("
            f"phone_number={self.phone_number}, "
            f"email={self.email})>"
        )