from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from models.models import EmailIntent, Priority, RoutingStatus, AuditAction


# ─── Auth Schemas ─────────────────────────────────────────────────────────────

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: "UserOut"


class LoginRequest(BaseModel):
    email: str
    password: str


# ─── User Schemas ─────────────────────────────────────────────────────────────

class UserCreate(BaseModel):
    email: str
    name: str
    role: str
    department: Optional[str] = None
    authority_level: int = Field(..., ge=1, le=10)
    is_mediator: bool = False
    password: Optional[str] = None


class UserOut(BaseModel):
    id: int
    email: str
    name: str
    role: str
    department: Optional[str]
    authority_level: int
    is_mediator: bool
    is_active: bool
    created_at: Optional[datetime]

    class Config:
        from_attributes = True


class UserUpdate(BaseModel):
    name: Optional[str] = None
    role: Optional[str] = None
    department: Optional[str] = None
    authority_level: Optional[int] = None
    is_active: Optional[bool] = None


# ─── Hierarchy Schemas ────────────────────────────────────────────────────────

class HierarchyConfigCreate(BaseModel):
    role: str
    authority_level: int
    description: Optional[str] = None
    must_cc_above_level: Optional[int] = None


class HierarchyConfigOut(BaseModel):
    id: int
    role: str
    authority_level: int
    description: Optional[str]
    must_cc_above_level: Optional[int]
    is_active: bool

    class Config:
        from_attributes = True


# ─── Routing Rule Schemas ─────────────────────────────────────────────────────

class RoutingRuleCreate(BaseModel):
    name: str
    from_role: str
    to_role: str
    intent_filter: Optional[str] = None
    department_filter: Optional[str] = None
    priority_boost: int = 0


class RoutingRuleOut(BaseModel):
    id: int
    name: str
    from_role: str
    to_role: str
    intent_filter: Optional[str]
    department_filter: Optional[str]
    priority_boost: int
    is_active: bool

    class Config:
        from_attributes = True


# ─── Keyword Map Schemas ──────────────────────────────────────────────────────

class KeywordMapCreate(BaseModel):
    keyword: str
    department: Optional[str] = None
    intent_hint: Optional[str] = None
    weight: float = 1.0


class KeywordMapOut(BaseModel):
    id: int
    keyword: str
    department: Optional[str]
    intent_hint: Optional[str]
    weight: float

    class Config:
        from_attributes = True


# ─── Email Analysis Schemas ───────────────────────────────────────────────────

class EmailAnalyzeRequest(BaseModel):
    """Submitted by the Chrome Extension when the mediator views an email."""
    gmail_message_id: Optional[str] = None
    subject: str
    sender_email: str
    sender_name: Optional[str] = None
    recipients_to: List[str] = []
    recipients_cc: List[str] = []
    recipients_bcc: List[str] = []
    body: str
    received_at: Optional[datetime] = None


class RoutingSuggestion(BaseModel):
    role: str
    email: Optional[str] = None
    name: Optional[str] = None
    reason: str
    priority: str = "High"


class EmailAnalysisResult(BaseModel):
    """Full AI analysis output returned to the extension."""
    email_log_id: int
    subject: str
    sender_email: str
    sender_role: Optional[str]
    sender_name: Optional[str]

    # AI Results
    intent: str
    priority: str
    ai_summary: str
    extracted_actions: List[str]
    extracted_deadlines: List[str]
    detected_departments: List[str]
    tags: List[str]

    # Validation
    cc_completeness_score: float
    missing_recipients: List[Dict[str, Any]]

    # Routing
    routing_suggestions: List[Dict[str, Any]]
    routing_status: str

    analyzed_at: Optional[datetime]

    class Config:
        from_attributes = True


class RoutingApprovalRequest(BaseModel):
    approved_routing: List[Dict[str, Any]]  # Selected recipients to forward to
    notes: Optional[str] = None


class EmailLogOut(BaseModel):
    id: int
    gmail_message_id: Optional[str]
    subject: str
    sender_email: str
    sender_role: Optional[str]
    sender_name: Optional[str]
    intent: str
    priority: str
    ai_summary: Optional[str]
    extracted_actions: List[Any]
    extracted_deadlines: List[Any]
    detected_departments: List[Any]
    tags: List[Any]
    cc_completeness_score: float
    missing_recipients: List[Any]
    routing_suggestions: List[Any]
    routing_status: str
    received_at: Optional[datetime]
    analyzed_at: Optional[datetime]
    forwarded_at: Optional[datetime]
    is_processed: bool

    class Config:
        from_attributes = True


# ─── Audit Log Schemas ────────────────────────────────────────────────────────

class AuditLogOut(BaseModel):
    id: int
    action: str
    actor_id: Optional[int]
    email_log_id: Optional[int]
    details: Dict[str, Any]
    ip_address: Optional[str]
    timestamp: Optional[datetime]
    actor: Optional[UserOut] = None

    class Config:
        from_attributes = True


# ─── Dashboard Schemas ────────────────────────────────────────────────────────

class DashboardStats(BaseModel):
    total_emails: int
    pending_routing: int
    forwarded_today: int
    avg_cc_score: float
    intent_breakdown: Dict[str, int]
    priority_breakdown: Dict[str, int]
    department_breakdown: Dict[str, int]
    recent_activity: List[Dict[str, Any]]


# Update forward references
TokenResponse.model_rebuild()
