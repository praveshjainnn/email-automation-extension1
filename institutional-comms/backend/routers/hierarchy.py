"""
Hierarchy Router — Manage users, roles, routing rules, and keyword maps.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from passlib.context import CryptContext

from database import get_db
from models.models import User, HierarchyConfig, RoutingRule, KeywordMap, AuditLog
from schemas.schemas import (
    UserCreate, UserOut, UserUpdate,
    HierarchyConfigCreate, HierarchyConfigOut,
    RoutingRuleCreate, RoutingRuleOut,
    KeywordMapCreate, KeywordMapOut,
)
from routers.auth import get_current_user, get_mediator_user

router = APIRouter()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ─── Users ────────────────────────────────────────────────────────────────────

@router.get("/users", response_model=List[UserOut], summary="List all institutional users")
async def list_users(
    role: Optional[str] = Query(None),
    department: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Returns all registered institutional users."""
    query = db.query(User)
    if role:
        query = query.filter(User.role == role)
    if department:
        query = query.filter(User.department == department)
    return query.order_by(User.authority_level).all()


@router.post("/users", response_model=UserOut, summary="Add a new institutional user")
async def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_mediator_user),
):
    """Register a new institutional user (mediator only)."""
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(status_code=400, detail="User with this email already exists")

    hashed = pwd_context.hash(payload.password) if payload.password else None
    user = User(
        email=payload.email.lower(),
        name=payload.name,
        role=payload.role,
        department=payload.department,
        authority_level=payload.authority_level,
        is_mediator=payload.is_mediator,
        hashed_password=hashed,
    )
    db.add(user)
    db.flush()

    audit = AuditLog(
        action="User Created",
        actor_id=current_user.id,
        details={"new_user_email": user.email, "role": user.role}
    )
    db.add(audit)
    db.commit()
    db.refresh(user)
    return user


@router.put("/users/{user_id}", response_model=UserOut, summary="Update a user")
async def update_user(
    user_id: int,
    payload: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_mediator_user),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(user, field, value)

    db.commit()
    db.refresh(user)
    return user


@router.delete("/users/{user_id}", summary="Deactivate a user")
async def deactivate_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_mediator_user),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_active = False
    db.commit()
    return {"message": f"User {user.email} deactivated"}


# ─── Hierarchy Configuration ──────────────────────────────────────────────────

@router.get("/config", response_model=List[HierarchyConfigOut], summary="Get hierarchy config")
async def get_hierarchy(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return db.query(HierarchyConfig).order_by(HierarchyConfig.authority_level).all()


@router.post("/config", response_model=HierarchyConfigOut, summary="Add hierarchy role config")
async def create_hierarchy_config(
    payload: HierarchyConfigCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_mediator_user),
):
    existing = db.query(HierarchyConfig).filter(HierarchyConfig.role == payload.role).first()
    if existing:
        raise HTTPException(status_code=400, detail=f"Config for role '{payload.role}' already exists")

    config = HierarchyConfig(**payload.model_dump())
    db.add(config)

    audit = AuditLog(action="Hierarchy Updated", actor_id=current_user.id,
                     details={"role": payload.role, "authority_level": payload.authority_level})
    db.add(audit)
    db.commit()
    db.refresh(config)
    return config


# ─── Routing Rules ────────────────────────────────────────────────────────────

@router.get("/routing-rules", response_model=List[RoutingRuleOut], summary="List routing rules")
async def list_routing_rules(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(RoutingRule).filter(RoutingRule.is_active == True).all()


@router.post("/routing-rules", response_model=RoutingRuleOut, summary="Create routing rule")
async def create_routing_rule(
    payload: RoutingRuleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_mediator_user),
):
    rule = RoutingRule(**payload.model_dump())
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return rule


@router.delete("/routing-rules/{rule_id}", summary="Delete routing rule")
async def delete_routing_rule(
    rule_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_mediator_user),
):
    rule = db.query(RoutingRule).filter(RoutingRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    rule.is_active = False
    db.commit()
    return {"message": "Routing rule deactivated"}


# ─── Keyword Map ──────────────────────────────────────────────────────────────

@router.get("/keywords", response_model=List[KeywordMapOut], summary="List keyword mappings")
async def list_keywords(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(KeywordMap).all()


@router.post("/keywords", response_model=KeywordMapOut, summary="Add keyword mapping")
async def add_keyword(
    payload: KeywordMapCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_mediator_user),
):
    kw = KeywordMap(**payload.model_dump())
    db.add(kw)
    db.commit()
    db.refresh(kw)
    return kw


@router.delete("/keywords/{kw_id}", summary="Delete keyword mapping")
async def delete_keyword(
    kw_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_mediator_user),
):
    kw = db.query(KeywordMap).filter(KeywordMap.id == kw_id).first()
    if not kw:
        raise HTTPException(status_code=404, detail="Keyword not found")
    db.delete(kw)
    db.commit()
    return {"message": "Keyword deleted"}
