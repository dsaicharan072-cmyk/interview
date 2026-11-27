import uuid
from typing import Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.audit import AuditLog
from app.core.logging import logger


async def record_audit_log(
    db: AsyncSession,
    action: str,
    target: str,
    actor_id: Optional[uuid.UUID] = None,
    meta: Optional[dict[str, Any]] = None,
) -> AuditLog:
    """Record an append-only audit log entry."""
    entry = AuditLog(
        actor_id=actor_id,
        action=action,
        target=target,
        meta=meta,
    )
    db.add(entry)
    # Flushed with transaction
    logger.info("AUDIT: action=%s target=%s actor=%s", action, target, str(actor_id))
    return entry
