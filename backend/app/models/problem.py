import uuid
from datetime import datetime, timezone
from typing import Any, Optional
from sqlalchemy import CheckConstraint, DateTime, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import GUID, Base


class Problem(Base):
    __tablename__ = "problems"

    id: Mapped[uuid.UUID] = mapped_column(
        GUID,
        primary_key=True,
        default=uuid.uuid4,
    )
    domain: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        index=True,
    )  # 'dsa' | 'web'
    kind: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
    )
    topic: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
        index=True,
    )
    difficulty: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        index=True,
    )  # 'easy' | 'medium' | 'hard'
    statement: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    constraints: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    visible_tests: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON,
        nullable=False,
        default=list,
    )
    hidden_tests: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON,
        nullable=False,
        default=list,
    )  # Hidden: never sent to client!
    reference_solution: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )  # Hidden: never sent to client!
    validation: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
    )
    source: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="ai",
    )
    times_served: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    __table_args__ = (
        CheckConstraint("domain IN ('dsa', 'web')", name="ck_problems_valid_domain"),
        CheckConstraint("difficulty IN ('easy', 'medium', 'hard')", name="ck_problems_valid_difficulty"),
    )
