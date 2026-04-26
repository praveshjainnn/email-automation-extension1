"""
Audit Router — Immutable audit trail for all system actions.
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session, joinedload
from typing import List, Optional

from database import get_db
from models.models import AuditLog, User
from schemas.schemas import AuditLogOut
from routers.auth import get_current_user, get_mediator_user

router = APIRouter()


@router.get("/", response_model=List[AuditLogOut], summary="List all audit logs")
async def list_audit_logs(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    action: Optional[str] = Query(None, description="Filter by action type"),
    actor_id: Optional[int] = Query(None, description="Filter by actor user ID"),
    email_log_id: Optional[int] = Query(None, description="Filter by email log ID"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_mediator_user),
):
    """
    Returns paginated audit logs. Only accessible to mediators.
    Supports filtering by action type, actor, and email.
    """
    query = db.query(AuditLog).options(joinedload(AuditLog.actor))

    if action:
        query = query.filter(AuditLog.action == action)
    if actor_id:
        query = query.filter(AuditLog.actor_id == actor_id)
    if email_log_id:
        query = query.filter(AuditLog.email_log_id == email_log_id)

    logs = query.order_by(AuditLog.timestamp.desc()).offset(offset).limit(limit).all()
    return logs


@router.get("/email/{email_log_id}", response_model=List[AuditLogOut], summary="Audit trail for an email")
async def get_email_audit_trail(
    email_log_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Returns the complete audit trail for a specific email — from analysis to forwarding."""
    logs = (
        db.query(AuditLog)
        .options(joinedload(AuditLog.actor))
        .filter(AuditLog.email_log_id == email_log_id)
        .order_by(AuditLog.timestamp.asc())
        .all()
    )
    return logs


@router.get("/summary", summary="Audit summary statistics")
async def audit_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_mediator_user),
):
    """Returns counts grouped by action type."""
    from sqlalchemy import func

    results = (
        db.query(AuditLog.action, func.count(AuditLog.id).label("count"))
        .group_by(AuditLog.action)
        .all()
    )
    return {row.action: row.count for row in results}
