"""
Dashboard Router — Analytics and statistics for the mediator dashboard.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from collections import defaultdict
from datetime import datetime, timedelta

from database import get_db
from models.models import EmailLog, AuditLog, User
from schemas.schemas import DashboardStats
from routers.auth import get_current_user, get_mediator_user

router = APIRouter()


@router.get("/stats", summary="Dashboard statistics")
async def get_dashboard_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Returns aggregate statistics for the mediator dashboard."""
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)

    total_emails = db.query(func.count(EmailLog.id)).scalar() or 0
    pending = db.query(func.count(EmailLog.id)).filter(EmailLog.routing_status == "Pending").scalar() or 0
    forwarded_today = db.query(func.count(EmailLog.id)).filter(
        EmailLog.routing_status == "Forwarded",
        EmailLog.forwarded_at >= today_start
    ).scalar() or 0
    avg_score_row = db.query(func.avg(EmailLog.cc_completeness_score)).scalar()
    avg_score = round(float(avg_score_row or 0), 1)

    # Intent breakdown
    intent_rows = db.query(EmailLog.intent, func.count(EmailLog.id)).group_by(EmailLog.intent).all()
    intent_breakdown = {row[0] or "Unknown": row[1] for row in intent_rows}

    # Priority breakdown
    priority_rows = db.query(EmailLog.priority, func.count(EmailLog.id)).group_by(EmailLog.priority).all()
    priority_breakdown = {row[0] or "Medium": row[1] for row in priority_rows}

    # Department breakdown (from JSON arrays — simplified)
    all_emails = db.query(EmailLog.detected_departments).all()
    dept_count = defaultdict(int)
    for (depts,) in all_emails:
        if depts:
            for d in (depts if isinstance(depts, list) else []):
                dept_count[d] += 1

    # Recent activity (last 10 audit logs)
    recent_logs = (
        db.query(AuditLog)
        .order_by(AuditLog.timestamp.desc())
        .limit(10)
        .all()
    )
    recent_activity = [
        {
            "action": log.action,
            "timestamp": log.timestamp.isoformat() if log.timestamp else None,
            "email_log_id": log.email_log_id,
            "details": log.details,
        }
        for log in recent_logs
    ]

    return {
        "total_emails": total_emails,
        "pending_routing": pending,
        "forwarded_today": forwarded_today,
        "avg_cc_score": avg_score,
        "intent_breakdown": intent_breakdown,
        "priority_breakdown": priority_breakdown,
        "department_breakdown": dict(dept_count),
        "recent_activity": recent_activity,
    }


@router.get("/health", summary="Communication health overview")
async def communication_health(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Returns communication health metrics over the last 7 days."""
    seven_days_ago = datetime.utcnow() - timedelta(days=7)

    emails_last_7 = db.query(EmailLog).filter(EmailLog.analyzed_at >= seven_days_ago).all()

    daily_counts = defaultdict(int)
    daily_scores = defaultdict(list)

    for email in emails_last_7:
        if email.analyzed_at:
            day = email.analyzed_at.strftime("%Y-%m-%d")
            daily_counts[day] += 1
            if email.cc_completeness_score:
                daily_scores[day].append(email.cc_completeness_score)

    return {
        "daily_email_counts": dict(daily_counts),
        "daily_avg_cc_scores": {
            day: round(sum(scores) / len(scores), 1)
            for day, scores in daily_scores.items()
        },
        "total_last_7_days": len(emails_last_7),
    }
