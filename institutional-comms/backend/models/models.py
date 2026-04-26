from sqlalchemy import (
    Column, Integer, String, Text, Float, Boolean,
    DateTime, JSON, ForeignKey, Enum
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from database import Base


# ─── Enums ────────────────────────────────────────────────────────────────────

class EmailIntent(str, enum.Enum):
    INFORMATIONAL = "Informational"
    ACTION_REQUIRED = "Action Required"
    APPROVAL_REQUIRED = "Approval Required"
    COMPLIANCE = "Compliance"
    FINANCIAL = "Financial"
    URGENT = "Urgent"
    UNKNOWN = "Unknown"


class Priority(str, enum.Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"


class RoutingStatus(str, enum.Enum):
    PENDING = "Pending"
    APPROVED = "Approved"
    FORWARDED = "Forwarded"
    REJECTED = "Rejected"


class AuditAction(str, enum.Enum):
    EMAIL_ANALYZED = "Email Analyzed"
    ROUTING_SUGGESTED = "Routing Suggested"
    ROUTING_APPROVED = "Routing Approved"
    EMAIL_FORWARDED = "Email Forwarded"
    ROUTING_REJECTED = "Routing Rejected"
    USER_LOGIN = "User Login"
    USER_CREATED = "User Created"
    HIERARCHY_UPDATED = "Hierarchy Updated"


# ─── Models ───────────────────────────────────────────────────────────────────

class User(Base):
    """Institutional users with predefined roles and authority levels."""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    name = Column(String(255), nullable=False)
    role = Column(String(100), nullable=False)          # e.g. Registrar, Dean, HOD
    department = Column(String(100), nullable=True)     # e.g. Computer Science
    authority_level = Column(Integer, nullable=False)   # 1=highest (Registrar), 5=lowest
    is_mediator = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    hashed_password = Column(String(255), nullable=True)  # For local auth
    google_sub = Column(String(255), nullable=True)       # Google OAuth sub
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    audit_logs = relationship("AuditLog", back_populates="actor")


class HierarchyConfig(Base):
    """Defines the institutional authority hierarchy and CC requirements."""
    __tablename__ = "hierarchy"

    id = Column(Integer, primary_key=True, index=True)
    role = Column(String(100), unique=True, nullable=False)
    authority_level = Column(Integer, nullable=False)
    description = Column(Text, nullable=True)
    must_cc_above_level = Column(Integer, nullable=True)  # Authority level above which CC is required
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class RoutingRule(Base):
    """Deterministic routing policy: from_role → to_role under conditions."""
    __tablename__ = "routing_rules"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    from_role = Column(String(100), nullable=False)
    to_role = Column(String(100), nullable=False)
    intent_filter = Column(String(100), nullable=True)      # Optional: only apply for this intent
    department_filter = Column(String(100), nullable=True)  # Optional: only for this department
    priority_boost = Column(Integer, default=0)             # +1 urgency if matched
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class KeywordMap(Base):
    """Maps keywords found in emails to departments or intent categories."""
    __tablename__ = "keyword_map"

    id = Column(Integer, primary_key=True, index=True)
    keyword = Column(String(255), nullable=False, index=True)
    department = Column(String(100), nullable=True)
    intent_hint = Column(String(100), nullable=True)
    weight = Column(Float, default=1.0)  # Higher weight = stronger signal
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class EmailLog(Base):
    """Processed email analysis record — the core data entity."""
    __tablename__ = "email_logs"

    id = Column(Integer, primary_key=True, index=True)
    gmail_message_id = Column(String(255), unique=True, nullable=True, index=True)
    subject = Column(String(500), nullable=False)
    sender_email = Column(String(255), nullable=False)
    sender_role = Column(String(100), nullable=True)
    sender_name = Column(String(255), nullable=True)
    recipients_to = Column(JSON, default=list)    # List of "To" emails
    recipients_cc = Column(JSON, default=list)    # List of "CC" emails
    recipients_bcc = Column(JSON, default=list)   # List of "BCC" emails
    body_snippet = Column(Text, nullable=True)    # First 500 chars for display
    body_full = Column(Text, nullable=True)       # Full email body for AI processing

    # AI Analysis Results
    intent = Column(String(100), default=EmailIntent.UNKNOWN)
    priority = Column(String(50), default=Priority.MEDIUM)
    ai_summary = Column(Text, nullable=True)
    extracted_actions = Column(JSON, default=list)    # List of action items
    extracted_deadlines = Column(JSON, default=list)  # List of deadline strings
    detected_departments = Column(JSON, default=list) # List of dept names
    tags = Column(JSON, default=list)                 # Authority, Dept, Intent, Priority tags

    # Validation
    cc_completeness_score = Column(Float, default=0.0)  # 0-100
    missing_recipients = Column(JSON, default=list)     # List of missing role emails

    # Routing
    routing_suggestions = Column(JSON, default=list)   # List of {role, email, reason}
    routing_status = Column(String(50), default=RoutingStatus.PENDING)
    approved_routing = Column(JSON, default=list)      # Finalized routing after mediator approval

    # Metadata
    received_at = Column(DateTime(timezone=True), nullable=True)
    analyzed_at = Column(DateTime(timezone=True), server_default=func.now())
    forwarded_at = Column(DateTime(timezone=True), nullable=True)
    is_processed = Column(Boolean, default=False)

    # Relationships
    audit_logs = relationship("AuditLog", back_populates="email_log")


class AuditLog(Base):
    """Immutable audit trail for all mediator and system actions."""
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    action = Column(String(100), nullable=False)
    actor_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    email_log_id = Column(Integer, ForeignKey("email_logs.id"), nullable=True)
    details = Column(JSON, default=dict)   # Flexible action-specific details
    ip_address = Column(String(50), nullable=True)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    actor = relationship("User", back_populates="audit_logs")
    email_log = relationship("EmailLog", back_populates="audit_logs")
