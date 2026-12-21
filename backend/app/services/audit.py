"""Audit logging and notification helpers."""

from typing import Optional
from sqlalchemy.orm import Session
from app.models.entities import AuditLog, Notification


def log_audit(
    db: Session,
    action: str,
    actor_id: Optional[int] = None,
    actor_username: str = "system",
    resource_type: str = "",
    resource_id: str = "",
    detail: Optional[dict] = None,
) -> None:
    db.add(
        AuditLog(
            actor_id=actor_id,
            actor_username=actor_username,
            action=action,
            resource_type=resource_type,
            resource_id=str(resource_id),
            detail=detail or {},
        )
    )


def notify(
    db: Session,
    user_id: int,
    title: str,
    message: str,
    category: str = "INFO",
    link: str = "",
) -> None:
    db.add(
        Notification(
            user_id=user_id,
            title=title[:160],
            message=message,
            category=category,
            link=link,
        )
    )
