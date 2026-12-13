import uuid

from sqlalchemy import (
    Column,
    String,
    Text,
    DateTime,
    ForeignKey,
    func,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB

from app.database import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"

    audit_id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    actor_user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("ats_users.user_id"),
        nullable=True,
    )

    action = Column(String(100), nullable=False)
    resource_type = Column(String(100), nullable=False)

    resource_id = Column(UUID(as_uuid=True), nullable=True)

    event_status = Column(String(30), nullable=False)
    event_description = Column(Text, nullable=True)

    event_metadata = Column(
        JSONB,
        nullable=False,
        default=dict,
    )

    request_id = Column(String(100), nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )