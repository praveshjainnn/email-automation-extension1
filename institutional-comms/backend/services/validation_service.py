"""
Validation Service — Checks CC/BCC completeness against institutional hierarchy.
Calculates a communication health score and flags missing stakeholders.
"""
from typing import List, Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session
from models.models import User, HierarchyConfig
from services.routing_engine import DEFAULT_HIERARCHY, MANDATORY_CC_ROLES


def _normalize_emails(emails: List[str]) -> List[str]:
    """Lowercase and strip all email addresses."""
    return [e.strip().lower() for e in emails if e and "@" in e]


def get_all_recipient_emails(to: List[str], cc: List[str], bcc: List[str]) -> List[str]:
    """Merge and normalize all provided email recipients."""
    all_emails = _normalize_emails(to) + _normalize_emails(cc) + _normalize_emails(bcc)
    return list(set(all_emails))


def validate_cc_completeness(
    sender_email: str,
    to_emails: List[str],
    cc_emails: List[str],
    bcc_emails: List[str],
    intent: str,
    priority: str,
    db: Session,
) -> Tuple[float, List[Dict[str, Any]]]:
    """
    Validates whether required stakeholders are included in CC/BCC.

    Returns:
        Tuple of (score: float 0-100, missing_recipients: List[Dict])
    """
    all_recipient_emails = get_all_recipient_emails(to_emails, cc_emails, bcc_emails)
    missing = []

    # ── Get sender info ────────────────────────────────────────────────────
    sender = db.query(User).filter(User.email == sender_email.lower()).first()
    sender_level = (
        sender.authority_level
        if sender
        else DEFAULT_HIERARCHY.get("Faculty", 5)
    )

    # ── Identify which roles must be included based on hierarchy ───────────
    # Rule: For high-priority matters, all roles above sender must be included

    high_priority = priority in ("High", "Critical") or intent in (
        "Urgent", "Approval Required", "Compliance", "Financial"
    )

    required_roles = []

    if high_priority:
        # Get all roles with authority_level < sender's level (i.e., senior roles)
        senior_users = db.query(User).filter(
            User.authority_level < sender_level,
            User.is_active == True,
            User.email != sender_email.lower(),
        ).all()
        required_roles = [(u.email.lower(), u.role, u.name) for u in senior_users]
    else:
        # Standard: immediate superior (authority_level = sender_level - 1)
        superior_level = max(1, sender_level - 1)
        superior_users = db.query(User).filter(
            User.authority_level == superior_level,
            User.is_active == True,
        ).all()
        required_roles = [(u.email.lower(), u.role, u.name) for u in superior_users]

    # ── Check mandatory CC roles (always required for certain intents) ──────
    if intent in ("Compliance", "Financial", "Approval Required"):
        mandatory_users = db.query(User).filter(
            User.role.in_(MANDATORY_CC_ROLES),
            User.is_active == True,
        ).all()
        for mu in mandatory_users:
            entry = (mu.email.lower(), mu.role, mu.name)
            if entry not in required_roles:
                required_roles.append(entry)

    # ── Identify missing recipients ────────────────────────────────────────
    total_required = len(required_roles)
    included_count = 0

    for email, role, name in required_roles:
        if email in all_recipient_emails:
            included_count += 1
        else:
            # Don't flag sender themselves as missing
            if email != sender_email.lower():
                missing.append({
                    "email": email,
                    "role": role,
                    "name": name,
                    "reason": f"{role} should be CC'd for {intent} emails",
                })

    # ── Calculate score ────────────────────────────────────────────────────
    if total_required == 0:
        score = 100.0  # No requirements → perfect score
    else:
        score = (included_count / total_required) * 100.0

    # Bonus: if all mandatory roles are included, boost score
    mandatory_present = all(
        any(m_entry[0] in all_recipient_emails for m_entry in required_roles
            if m_entry[1] in MANDATORY_CC_ROLES)
        for _ in [1]  # single iteration trick
    )
    if mandatory_present and score > 0:
        score = min(100.0, score + 5.0)

    return round(score, 1), missing


def build_communication_tags(
    sender_role: Optional[str],
    intent: str,
    priority: str,
    departments: List[str],
    cc_score: float
) -> List[str]:
    """Build descriptive tags for the email."""
    tags = []

    if sender_role:
        tags.append(f"From: {sender_role}")

    tags.append(f"Intent: {intent}")
    tags.append(f"Priority: {priority}")

    for dept in departments[:2]:
        tags.append(f"Dept: {dept}")

    if cc_score >= 90:
        tags.append("CC: Complete ✓")
    elif cc_score >= 60:
        tags.append("CC: Partial ⚠")
    else:
        tags.append("CC: Incomplete ✗")

    return tags
