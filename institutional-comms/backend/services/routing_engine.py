"""
Routing Engine — Deterministic policy-based email routing.
Maps sender role + intent + department to suggested recipients.
"""
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from models.models import User, HierarchyConfig, RoutingRule


# ─── Authority Hierarchy Constants ────────────────────────────────────────────
# Lower number = higher authority
DEFAULT_HIERARCHY = {
    "Registrar": 1,
    "Vice Chancellor": 1,
    "Chancellor": 1,
    "Director": 2,
    "Dean": 2,
    "Principal": 2,
    "Deputy Registrar": 3,
    "HOD": 3,
    "Department Head": 3,
    "Professor": 4,
    "Associate Professor": 4,
    "Assistant Professor": 5,
    "Faculty": 5,
    "Lecturer": 5,
    "Administrative Officer": 4,
    "Admin Staff": 5,
    "Lab Assistant": 6,
    "Support Staff": 6,
}

# Roles that always need to be CC'd for high-priority communications
MANDATORY_CC_ROLES = ["Registrar", "Dean", "Director"]

# Routing matrix: {sender_role: {intent: [suggested_roles]}}
ROUTING_MATRIX = {
    "Registrar": {
        "Informational": ["Dean", "HOD", "Faculty"],
        "Action Required": ["Dean", "HOD"],
        "Approval Required": ["Vice Chancellor"],
        "Compliance": ["Dean", "HOD", "Administrative Officer"],
        "Financial": ["Dean", "Administrative Officer"],
        "Urgent": ["Dean", "HOD", "Faculty"],
        "Unknown": ["Dean"],
    },
    "Dean": {
        "Informational": ["HOD", "Faculty"],
        "Action Required": ["HOD"],
        "Approval Required": ["Registrar"],
        "Compliance": ["HOD", "Administrative Officer"],
        "Financial": ["Registrar", "Administrative Officer"],
        "Urgent": ["HOD", "Faculty", "Registrar"],
        "Unknown": ["HOD"],
    },
    "HOD": {
        "Informational": ["Faculty"],
        "Action Required": ["Faculty", "Dean"],
        "Approval Required": ["Dean"],
        "Compliance": ["Dean", "Faculty"],
        "Financial": ["Dean", "Registrar"],
        "Urgent": ["Dean", "Faculty"],
        "Unknown": ["Faculty"],
    },
    "Faculty": {
        "Informational": ["HOD"],
        "Action Required": ["HOD"],
        "Approval Required": ["HOD", "Dean"],
        "Compliance": ["HOD"],
        "Financial": ["HOD", "Dean"],
        "Urgent": ["HOD", "Dean"],
        "Unknown": ["HOD"],
    },
}

# Default fallback for unrecognized source roles
DEFAULT_ROUTING = ["Registrar", "Dean"]


def get_sender_role(sender_email: str, db: Session) -> Optional[str]:
    """Look up the sender's role from the users table."""
    user = db.query(User).filter(User.email == sender_email).first()
    return user.role if user else None


def _get_authority_level(role: str, db: Session) -> int:
    """Get authority level from DB or fall back to defaults."""
    config = db.query(HierarchyConfig).filter(
        HierarchyConfig.role == role,
        HierarchyConfig.is_active == True
    ).first()
    if config:
        return config.authority_level
    return DEFAULT_HIERARCHY.get(role, 5)


def _find_users_by_roles(roles: List[str], db: Session) -> List[Dict[str, Any]]:
    """Return user records matching the given roles."""
    users = db.query(User).filter(
        User.role.in_(roles),
        User.is_active == True
    ).all()
    return [
        {
            "role": u.role,
            "name": u.name,
            "email": u.email,
            "department": u.department,
            "authority_level": u.authority_level,
        }
        for u in users
    ]


def suggest_routing(
    sender_email: str,
    sender_role: Optional[str],
    intent: str,
    departments: List[str],
    db: Session,
) -> List[Dict[str, Any]]:
    """
    Determine routing suggestions based on:
    1. DB routing rules (custom policies)
    2. Role-based routing matrix
    3. Department-based targeting
    """
    suggestions = []
    seen_emails = set()

    # ── Step 1: Check custom DB routing rules ──────────────────────────────
    db_rules = db.query(RoutingRule).filter(
        RoutingRule.from_role == sender_role,
        RoutingRule.is_active == True
    ).all()

    for rule in db_rules:
        # Check intent filter
        if rule.intent_filter and rule.intent_filter != intent:
            continue
        # Check department filter
        if rule.department_filter and rule.department_filter not in departments:
            continue

        matched_users = _find_users_by_roles([rule.to_role], db)
        for user in matched_users:
            if user["email"] not in seen_emails:
                suggestions.append({
                    "role": rule.to_role,
                    "name": user["name"],
                    "email": user["email"],
                    "reason": f"Routing rule: '{rule.name}' — {sender_role} → {rule.to_role}",
                    "priority": "High" if rule.priority_boost > 0 else "Medium",
                    "source": "routing_rule",
                })
                seen_emails.add(user["email"])

    # ── Step 2: Role-based routing matrix ──────────────────────────────────
    matrix_roles = (
        ROUTING_MATRIX.get(sender_role, {}).get(intent, DEFAULT_ROUTING)
        if sender_role else DEFAULT_ROUTING
    )

    matched_users = _find_users_by_roles(matrix_roles, db)
    for user in matched_users:
        if user["email"] not in seen_emails:
            suggestions.append({
                "role": user["role"],
                "name": user["name"],
                "email": user["email"],
                "reason": f"Authority matrix: {sender_role or 'Unknown'} → {user['role']} for {intent}",
                "priority": "High" if intent in ("Urgent", "Action Required", "Approval Required") else "Medium",
                "source": "hierarchy_matrix",
            })
            seen_emails.add(user["email"])

    # ── Step 3: Department-specific routing ────────────────────────────────
    if departments:
        dept_hods = db.query(User).filter(
            User.department.in_(departments),
            User.role.in_(["HOD", "Department Head"]),
            User.is_active == True
        ).all()
        for u in dept_hods:
            if u.email not in seen_emails:
                suggestions.append({
                    "role": u.role,
                    "name": u.name,
                    "email": u.email,
                    "reason": f"Department relevance: {u.department}",
                    "priority": "Medium",
                    "source": "department_match",
                })
                seen_emails.add(u.email)

    # ── Sort: Urgent/Action Required items first ──────────────────────────
    priority_order = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}
    suggestions.sort(key=lambda x: priority_order.get(x.get("priority", "Medium"), 2))

    return suggestions[:8]  # Cap at 8 suggestions


def get_authority_level(role: str) -> int:
    """Public helper for authority level lookup (no DB needed)."""
    return DEFAULT_HIERARCHY.get(role, 5)
