import uuid
from datetime import datetime, timezone
from typing import Any, Optional
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, JSON, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import GUID, Base


class IntegrityEvent(Base):
    __tablename__ = "integrity_events"

    id: Mapped[uuid.UUID] = mapped_column(
        GUID,
        primary_key=True,
        default=uuid.uuid4,
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        GUID,
        ForeignKey("interview_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    type: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        index=True,
    )  # 'tab_hidden'|'window_blur'|'copy'|'cut'|'paste'|'fullscreen_exit'|'large_paste'|'devtools_hint'
    meta: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
    )
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationship
    session: Mapped["InterviewSession"] = relationship("InterviewSession", back_populates="integrity_events")

    __table_args__ = (
        CheckConstraint(
            "type IN ('tab_hidden', 'window_blur', 'copy', 'cut', 'paste', 'fullscreen_exit', 'large_paste', 'devtools_hint')",
            name="ck_integrity_events_valid_type",
        ),
    )
