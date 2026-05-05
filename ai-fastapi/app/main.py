from fastapi import Depends, FastAPI

from app.api.document_router import router as document_router
from app.api.intent_router import router as intent_router
from app.api.rag_router import router as rag_router
from app.core.config import get_settings
from app.core.security import verify_internal_api_key

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="AI CS Platform의 AI/RAG 서버입니다.",
)

app.include_router(
    document_router,
    prefix="/api/ai/documents",
    tags=["documents"],
)

app.include_router(
    intent_router,
    prefix="/api/ai/intent",
    tags=["intent"],
)

app.include_router(
    rag_router,
    prefix="/api/ai/rag",
    tags=["rag"],
)


@app.get("/")
def root():
    return {
        "message": settings.app_name,
        "docs": "/docs",
        "health": "/api/ai/health",
    }


@app.get("/api/ai/health")
def health_check():
    return {
        "status": "ok",
        "appName": settings.app_name,
        "env": settings.env,
        "message": "AI FastAPI server is running",
    }


@app.get("/api/ai/internal-test")
def internal_test(_: None = Depends(verify_internal_api_key)):
    return {
        "status": "ok",
        "message": "Internal API key check passed",
    }