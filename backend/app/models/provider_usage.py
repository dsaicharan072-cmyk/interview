import uuid
from sqlalchemy import CheckConstraint, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import GUID, Base


class ProviderUsage(Base):
    __tablename__ = "provider_usage"

    id: Mapped[uuid.UUID] = mapped_column(
        GUID,
        primary_key=True,
        default=uuid.uuid4,
    )
    date: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        index=True,
    )  # YYYY-MM-DD
    provider: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        index=True,
    )
    kind: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        index=True,
    )  # 'llm' | 'stt' | 'tts'
    requests: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )
    errors: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )
    rate_limited: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    __table_args__ = (
        CheckConstraint("kind IN ('llm', 'stt', 'tts')", name="ck_provider_usage_valid_kind"),
        UniqueConstraint("date", "provider", "kind", name="uq_provider_usage_date_provider_kind"),
    )
