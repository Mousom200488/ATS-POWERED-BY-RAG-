import uuid

from sqlalchemy import (
    Column,
    String,
    Integer,
    DateTime,
    ForeignKey,
    Index,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from pgvector.sqlalchemy import Vector

from app.database import Base


class ChunkEmbedding(Base):
    __tablename__ = "chunk_embeddings"

    embedding_id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    chunk_id = Column(
        UUID(as_uuid=True),
        ForeignKey("resume_chunks.chunk_id", ondelete="CASCADE"),
        nullable=False,
    )

    model_name = Column(String(150), nullable=False)
    model_version = Column(String(100), nullable=True)

    embedding = Column(Vector(1024), nullable=False)

    embedding_dimension = Column(
        Integer,
        nullable=False,
        default=1024,
    )

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    __table_args__ = (
        Index("idx_chunk_embeddings_chunk_id", "chunk_id"),
    )