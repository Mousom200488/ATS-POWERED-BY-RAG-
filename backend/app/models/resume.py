
from sqlalchemy import (
    Column,
    String,
    Text,
    BigInteger,
    DateTime,
    ForeignKey,
    CheckConstraint,
    Index,
    text,
    func,
)
from sqlalchemy.dialects.postgresql import UUID

from app.database import Base


class Resume(Base):
    __tablename__ = "resumes"

    resume_id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )

    phone_number = Column(
        String(30),
        ForeignKey("candidates.phone_number"),
        nullable=False,
    )

    candidate_id = Column(
        String(64),
        ForeignKey("candidates.candidate_id"),
        nullable=False,
    )

    original_filename = Column(String(500), nullable=False)
    stored_filename = Column(String(500), nullable=True)

    storage_type = Column(
        String(30),
        nullable=False,
        server_default=text("'LOCAL'"),
    )

    storage_path = Column(Text, nullable=False)
    file_extension = Column(String(10), nullable=False)
    mime_type = Column(String(100), nullable=False)
    file_size_bytes = Column(BigInteger, nullable=False)
    checksum_sha256 = Column(String(64), nullable=True)

    processing_status = Column(
        String(30),
        nullable=False,
        server_default=text("'UPLOADED'"),
    )

    processing_error = Column(Text, nullable=True)
    extracted_text = Column(Text, nullable=True)
    parser_version = Column(String(50), nullable=True)

    uploaded_by = Column(
        UUID(as_uuid=True),
        ForeignKey("ats_users.user_id"),
        nullable=True,
    )

    uploaded_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    processed_at = Column(DateTime(timezone=True), nullable=True)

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
        CheckConstraint(
            "LOWER(file_extension) IN ('pdf', 'docx')",
            name="chk_resume_extension",
        ),
        CheckConstraint(
            "file_size_bytes > 0",
            name="chk_resume_size",
        ),
        CheckConstraint(
            "processing_status IN "
            "('UPLOADED','PENDING','PROCESSING','COMPLETED','FAILED')",
            name="chk_resume_status",
        ),
        CheckConstraint(
            "storage_type IN ('LOCAL','S3','AZURE_BLOB')",
            name="chk_resume_storage",
        ),
        Index("idx_resumes_phone", "phone_number"),
        Index("idx_resumes_status", "processing_status"),
    )

    def __repr__(self):
        return (
            f"<Resume("
            f"resume_id={self.resume_id}, "
            f"phone_number={self.phone_number}, "
            f"status={self.processing_status}"
            f")>"
        )
