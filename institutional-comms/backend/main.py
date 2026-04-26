"""
Main FastAPI application entry point.
Institutional Communication Mediation System — Backend API
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uvicorn

from database import Base, engine
from config import settings
from routers.auth import router as auth_router
from routers.emails import router as email_router
from routers.hierarchy import router as hierarchy_router
from routers.audit import router as audit_router
from routers.dashboard import router as dashboard_router

# ─── Create DB Tables on Startup ──────────────────────────────────────────────
Base.metadata.create_all(bind=engine)

# ─── App Instance ─────────────────────────────────────────────────────────────
app = FastAPI(
    title="Institutional Communication Mediation API",
    description=(
        "AI-powered governance layer for institutional email communication.\n\n"
        "Features:\n"
        "- Role-based authority recognition\n"
        "- Email intent classification (Gemini AI)\n"
        "- Department detection\n"
        "- CC completeness validation\n"
        "- Smart routing suggestions\n"
        "- Audit trail\n"
    ),
    version="1.0.0",
    contact={"name": "Institutional IT Team"},
    docs_url="/docs",
    redoc_url="/redoc",
)

# ─── CORS ─────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production: restrict to Chrome Extension origin
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Routers ──────────────────────────────────────────────────────────────────
app.include_router(auth_router,      prefix="/auth",       tags=["Authentication"])
app.include_router(email_router,     prefix="/emails",     tags=["Email Processing"])
app.include_router(hierarchy_router, prefix="/hierarchy",  tags=["Hierarchy Management"])
app.include_router(audit_router,     prefix="/audit",      tags=["Audit Trail"])
app.include_router(dashboard_router, prefix="/dashboard",  tags=["Dashboard"])


# ─── Root & Health ────────────────────────────────────────────────────────────
@app.get("/", tags=["Root"])
async def root():
    return {
        "system": "AI-Based Institutional Communication Mediation System",
        "version": "1.0.0",
        "institution": settings.INSTITUTION_NAME,
        "status": "operational",
        "docs": "/docs",
    }


@app.get("/health", tags=["Root"])
async def health():
    return {"status": "healthy", "env": settings.APP_ENV}


# ─── Error Handlers ───────────────────────────────────────────────────────────
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    return JSONResponse(
        status_code=500,
        content={"detail": f"Internal server error: {str(exc)}"},
    )


# ─── Run ──────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info",
    )
