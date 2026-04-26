"""
Auth Router — Handles login, JWT token issuance, and Google OAuth2 flow.
"""
from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import Optional
import json

from database import get_db
from models.models import User, AuditLog
from schemas.schemas import TokenResponse, LoginRequest, UserOut
from config import settings

from jose import JWTError, jwt
from passlib.context import CryptContext

router = APIRouter()
security = HTTPBearer()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ─── JWT Helpers ──────────────────────────────────────────────────────────────

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> User:
    """FastAPI dependency: validates JWT and returns the current user."""
    payload = decode_token(credentials.credentials)
    email: str = payload.get("sub")
    if not email:
        raise HTTPException(status_code=401, detail="Invalid token payload")

    user = db.query(User).filter(User.email == email, User.is_active == True).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


def get_mediator_user(current_user: User = Depends(get_current_user)) -> User:
    """Require the current user to be a mediator."""
    if not current_user.is_mediator:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only mediators can perform this action"
        )
    return current_user


# ─── Routes ───────────────────────────────────────────────────────────────────

@router.post("/login", response_model=TokenResponse, summary="Mediator login")
async def login(payload: LoginRequest, db: Session = Depends(get_db)):
    """Authenticate a user with email & password. Returns a JWT access token."""
    user = db.query(User).filter(User.email == payload.email.lower()).first()

    if not user or not user.hashed_password:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    if not pwd_context.verify(payload.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is deactivated")

    token = create_access_token({"sub": user.email, "role": user.role, "is_mediator": user.is_mediator})

    # Audit log
    audit = AuditLog(
        action="User Login",
        actor_id=user.id,
        details={"email": user.email, "role": user.role}
    )
    db.add(audit)
    db.commit()

    return TokenResponse(
        access_token=token,
        user=UserOut.model_validate(user)
    )


@router.get("/me", response_model=UserOut, summary="Get current user profile")
async def get_me(current_user: User = Depends(get_current_user)):
    """Returns the profile of the currently authenticated user."""
    return current_user


@router.get("/google/url", summary="Get Google OAuth2 redirect URL")
async def google_oauth_url():
    """Returns the URL to redirect the user to for Google OAuth2 login."""
    try:
        from google_auth_oauthlib.flow import Flow
        flow = Flow.from_client_config(
            {
                "web": {
                    "client_id": settings.GOOGLE_CLIENT_ID,
                    "client_secret": settings.GOOGLE_CLIENT_SECRET,
                    "redirect_uris": [settings.GOOGLE_REDIRECT_URI],
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                }
            },
            scopes=[
                "openid",
                "https://www.googleapis.com/auth/userinfo.email",
                "https://www.googleapis.com/auth/userinfo.profile",
                "https://www.googleapis.com/auth/gmail.readonly",
                "https://www.googleapis.com/auth/gmail.send",
                "https://www.googleapis.com/auth/gmail.modify",
            ]
        )
        flow.redirect_uri = settings.GOOGLE_REDIRECT_URI
        auth_url, _ = flow.authorization_url(prompt="consent", access_type="offline")
        return {"auth_url": auth_url}
    except Exception as e:
        return {"auth_url": None, "error": str(e), "note": "Configure GOOGLE_CLIENT_ID in .env"}


@router.get("/google/callback", summary="Google OAuth2 callback")
async def google_callback(code: str, db: Session = Depends(get_db)):
    """Handles the OAuth2 callback from Google, issues a JWT."""
    try:
        from google_auth_oauthlib.flow import Flow
        from google.oauth2 import id_token
        import google.auth.transport.requests as google_requests
        import requests

        flow = Flow.from_client_config(
            {
                "web": {
                    "client_id": settings.GOOGLE_CLIENT_ID,
                    "client_secret": settings.GOOGLE_CLIENT_SECRET,
                    "redirect_uris": [settings.GOOGLE_REDIRECT_URI],
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                }
            },
            scopes=["openid", "email", "profile", "https://www.googleapis.com/auth/gmail.readonly"]
        )
        flow.redirect_uri = settings.GOOGLE_REDIRECT_URI
        flow.fetch_token(code=code)

        credentials = flow.credentials
        request_session = google_requests.Request()
        id_info = id_token.verify_oauth2_token(
            credentials.id_token, request_session, settings.GOOGLE_CLIENT_ID
        )

        email = id_info.get("email", "").lower()
        name = id_info.get("name", email)
        google_sub = id_info.get("sub", "")

        # Find or create user
        user = db.query(User).filter(User.email == email).first()
        if not user:
            user = User(
                email=email,
                name=name,
                role="Faculty",
                authority_level=5,
                google_sub=google_sub,
                is_mediator=False,
            )
            db.add(user)
            db.commit()
            db.refresh(user)

        token = create_access_token({
            "sub": user.email,
            "role": user.role,
            "is_mediator": user.is_mediator,
            "gmail_credentials": credentials.to_json()
        })

        return {"access_token": token, "token_type": "bearer"}

    except Exception as e:
        raise HTTPException(status_code=400, detail=f"OAuth error: {str(e)}")
