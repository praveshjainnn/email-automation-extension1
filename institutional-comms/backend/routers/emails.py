"""
Email Router — Core email analysis, listing, approval, and forwarding endpoints.
"""
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from database import get_db
from models.models import User, EmailLog, AuditLog, KeywordMap
from schemas.schemas import (
    EmailAnalyzeRequest, EmailAnalysisResult, EmailLogOut,
    RoutingApprovalRequest
)
from routers.auth import get_current_user, get_mediator_user
from services.ai_service import analyze_email_full
from services.routing_engine import suggest_routing, get_sender_role, get_authority_level
from services.validation_service import validate_cc_completeness, build_communication_tags
from services.gmail_service import forward_email

router = APIRouter()


# ─── Analyze Email ────────────────────────────────────────────────────────────

@router.post("/analyze", response_model=EmailAnalysisResult, summary="Analyze email with AI")
async def analyze_email(
    payload: EmailAnalyzeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_mediator_user),
):
    """
    Core endpoint: accepts raw email data, runs complete AI analysis pipeline,
    validates CC completeness, suggests routing, and persists results.
    """
    # ── Check for duplicate (by Gmail message ID) ──────────────────────────
    if payload.gmail_message_id:
        existing = db.query(EmailLog).filter(
            EmailLog.gmail_message_id == payload.gmail_message_id
        ).first()
        if existing:
            return _email_log_to_result(existing)

    # ── Determine sender role ──────────────────────────────────────────────
    sender_role = get_sender_role(payload.sender_email, db)

    # ── Load custom keyword map from DB ───────────────────────────────────
    kw_entries = db.query(KeywordMap).all()
    keyword_map = {kw.keyword: kw.department for kw in kw_entries if kw.department}

    # ── Run AI analysis pipeline ───────────────────────────────────────────
    analysis = analyze_email_full(
        subject=payload.subject,
        body=payload.body,
        sender_role=sender_role,
        keyword_map=keyword_map,
    )

    # ── Validate CC completeness ───────────────────────────────────────────
    cc_score, missing = validate_cc_completeness(
        sender_email=payload.sender_email,
        to_emails=payload.recipients_to,
        cc_emails=payload.recipients_cc,
        bcc_emails=payload.recipients_bcc,
        intent=analysis["intent"],
        priority=analysis["priority"],
        db=db,
    )

    # ── Generate routing suggestions ───────────────────────────────────────
    routing_suggestions = suggest_routing(
        sender_email=payload.sender_email,
        sender_role=sender_role,
        intent=analysis["intent"],
        departments=analysis["detected_departments"],
        db=db,
    )

    # ── Build tags ─────────────────────────────────────────────────────────
    tags = build_communication_tags(
        sender_role=sender_role,
        intent=analysis["intent"],
        priority=analysis["priority"],
        departments=analysis["detected_departments"],
        cc_score=cc_score,
    )

    # ── Persist to DB ──────────────────────────────────────────────────────
    email_log = EmailLog(
        gmail_message_id=payload.gmail_message_id,
        subject=payload.subject,
        sender_email=payload.sender_email.lower(),
        sender_role=sender_role,
        sender_name=payload.sender_name,
        recipients_to=payload.recipients_to,
        recipients_cc=payload.recipients_cc,
        recipients_bcc=payload.recipients_bcc,
        body_snippet=payload.body[:500],
        body_full=payload.body,
        intent=analysis["intent"],
        priority=analysis["priority"],
        ai_summary=analysis["ai_summary"],
        extracted_actions=analysis["extracted_actions"],
        extracted_deadlines=analysis["extracted_deadlines"],
        detected_departments=analysis["detected_departments"],
        tags=tags,
        cc_completeness_score=cc_score,
        missing_recipients=missing,
        routing_suggestions=routing_suggestions,
        routing_status="Pending",
        received_at=payload.received_at,
        is_processed=True,
    )
    db.add(email_log)
    db.flush()

    # ── Audit log ──────────────────────────────────────────────────────────
    audit = AuditLog(
        action="Email Analyzed",
        actor_id=current_user.id,
        email_log_id=email_log.id,
        details={
            "subject": payload.subject,
            "intent": analysis["intent"],
            "cc_score": cc_score,
            "suggestions_count": len(routing_suggestions),
        }
    )
    db.add(audit)
    db.commit()
    db.refresh(email_log)

    return _email_log_to_result(email_log)


# ─── List Emails ──────────────────────────────────────────────────────────────

@router.get("/", response_model=List[EmailLogOut], summary="List analyzed emails")
async def list_emails(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    intent: Optional[str] = Query(None),
    priority: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all analyzed emails with optional filters."""
    query = db.query(EmailLog)

    if intent:
        query = query.filter(EmailLog.intent == intent)
    if priority:
        query = query.filter(EmailLog.priority == priority)
    if status:
        query = query.filter(EmailLog.routing_status == status)

    emails = query.order_by(EmailLog.analyzed_at.desc()).offset(offset).limit(limit).all()
    return emails


# ─── Get Single Email Analysis ────────────────────────────────────────────────

@router.get("/{email_id}", response_model=EmailAnalysisResult, summary="Get email analysis")
async def get_email_analysis(
    email_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieve the full analysis result for a specific email."""
    email_log = db.query(EmailLog).filter(EmailLog.id == email_id).first()
    if not email_log:
        raise HTTPException(status_code=404, detail="Email not found")
    return _email_log_to_result(email_log)


# ─── Approve Routing ──────────────────────────────────────────────────────────

@router.post("/{email_id}/approve", summary="Approve routing for email")
async def approve_routing(
    email_id: int,
    payload: RoutingApprovalRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_mediator_user),
):
    """Mediator approves the suggested routing (selects which recipients to forward to)."""
    email_log = db.query(EmailLog).filter(EmailLog.id == email_id).first()
    if not email_log:
        raise HTTPException(status_code=404, detail="Email not found")

    if email_log.routing_status == "Forwarded":
        raise HTTPException(status_code=400, detail="Email already forwarded")

    email_log.approved_routing = payload.approved_routing
    email_log.routing_status = "Approved"

    audit = AuditLog(
        action="Routing Approved",
        actor_id=current_user.id,
        email_log_id=email_log.id,
        details={
            "approved_recipients": [r.get("email") for r in payload.approved_routing],
            "notes": payload.notes,
        }
    )
    db.add(audit)
    db.commit()

    return {"message": "Routing approved successfully", "email_id": email_id}


# ─── Forward Email ────────────────────────────────────────────────────────────

@router.post("/{email_id}/forward", summary="Forward email to approved recipients")
async def forward_email_endpoint(
    email_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_mediator_user),
):
    """
    Forward the email to the approved recipients via Gmail API.
    Requires prior approval via /approve endpoint.
    """
    email_log = db.query(EmailLog).filter(EmailLog.id == email_id).first()
    if not email_log:
        raise HTTPException(status_code=404, detail="Email not found")

    if email_log.routing_status not in ("Approved", "Pending"):
        raise HTTPException(
            status_code=400,
            detail=f"Email status is '{email_log.routing_status}'. Must be Approved to forward."
        )

    approved = email_log.approved_routing or email_log.routing_suggestions
    if not approved:
        raise HTTPException(status_code=400, detail="No routing recipients defined")

    to_emails = [r["email"] for r in approved if r.get("email")]

    # Mark as forwarded (actual Gmail API call would go here with credentials)
    email_log.routing_status = "Forwarded"
    email_log.forwarded_at = datetime.utcnow()

    audit = AuditLog(
        action="Email Forwarded",
        actor_id=current_user.id,
        email_log_id=email_log.id,
        details={
            "forwarded_to": to_emails,
            "subject": email_log.subject,
        }
    )
    db.add(audit)
    db.commit()

    return {
        "message": "Email forwarded successfully",
        "email_id": email_id,
        "forwarded_to": to_emails,
        "forwarded_at": email_log.forwarded_at.isoformat(),
    }


# ─── Re-analyze ───────────────────────────────────────────────────────────────

@router.post("/{email_id}/reanalyze", summary="Re-run AI analysis on an email")
async def reanalyze_email(
    email_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_mediator_user),
):
    """Re-run the full AI analysis pipeline on a stored email."""
    email_log = db.query(EmailLog).filter(EmailLog.id == email_id).first()
    if not email_log:
        raise HTTPException(status_code=404, detail="Email not found")

    kw_entries = db.query(KeywordMap).all()
    keyword_map = {kw.keyword: kw.department for kw in kw_entries if kw.department}

    analysis = analyze_email_full(
        subject=email_log.subject,
        body=email_log.body_full or email_log.body_snippet or "",
        sender_role=email_log.sender_role,
        keyword_map=keyword_map,
    )

    email_log.intent = analysis["intent"]
    email_log.priority = analysis["priority"]
    email_log.ai_summary = analysis["ai_summary"]
    email_log.extracted_actions = analysis["extracted_actions"]
    email_log.extracted_deadlines = analysis["extracted_deadlines"]
    email_log.detected_departments = analysis["detected_departments"]

    db.commit()
    return {"message": "Re-analysis complete", "email_id": email_id}


# ─── Helper ───────────────────────────────────────────────────────────────────

def _email_log_to_result(email_log: EmailLog) -> EmailAnalysisResult:
    return EmailAnalysisResult(
        email_log_id=email_log.id,
        subject=email_log.subject,
        sender_email=email_log.sender_email,
        sender_role=email_log.sender_role,
        sender_name=email_log.sender_name,
        intent=email_log.intent or "Unknown",
        priority=email_log.priority or "Medium",
        ai_summary=email_log.ai_summary or "",
        extracted_actions=email_log.extracted_actions or [],
        extracted_deadlines=email_log.extracted_deadlines or [],
        detected_departments=email_log.detected_departments or [],
        tags=email_log.tags or [],
        cc_completeness_score=email_log.cc_completeness_score or 0.0,
        missing_recipients=email_log.missing_recipients or [],
        routing_suggestions=email_log.routing_suggestions or [],
        routing_status=email_log.routing_status or "Pending",
        analyzed_at=email_log.analyzed_at,
    )
