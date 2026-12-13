
from sqlalchemy import (
    Column,
    String,
    Text,
    Integer,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    CheckConstraint,
    Index,
    text,
    func,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB

from app.database import Base


class ResumeChunk(Base):
    __tablename__ = "resume_chunks"

    chunk_id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )

    resume_id = Column(
        UUID(as_uuid=True),
        ForeignKey("resumes.resume_id", ondelete="RESTRICT"),
        nullable=False,
    )

    candidate_id = Column(
        String(64),
        ForeignKey("candidates.candidate_id"),
        nullable=False,
    )

    chunk_index = Column(Integer, nullable=False)
    chunk_text = Column(Text, nullable=False)
    token_count = Column(Integer, nullable=False)

    section_name = Column(String(150), nullable=True)

    start_offset = Column(Integer, nullable=True)
    end_offset = Column(Integer, nullable=True)

    chunk_metadata = Column(
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
    )

    chunking_version = Column(String(50), nullable=True)
    tokenizer_name = Column(String(100), nullable=True)
    content_hash = Column(String(64), nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    __table_args__ = (
        UniqueConstraint(
            "resume_id",
            "chunk_index",
            name="uq_resume_chunk_index",
        ),
        CheckConstraint(
            "token_count > 0",
            name="chk_chunk_token_count",
        ),
        CheckConstraint(
            "start_offset IS NULL OR end_offset IS NULL "
            "OR end_offset >= start_offset",
            name="chk_chunk_offsets",
        ),
        Index("idx_chunks_resume", "resume_id"),
        Index("idx_chunks_candidate", "candidate_id"),
    )

    def __repr__(self):
        return (
            f"<ResumeChunk("
            f"chunk_id={self.chunk_id}, "
            f"resume_id={self.resume_id}, "
            f"chunk_index={self.chunk_index}"
            f")>"
        )
