"""
API routes for Agent Runtime
"""
from fastapi import APIRouter

from app.api.v1 import agents, health, knowledge

router = APIRouter()

# Include versioned routers
router.include_router(health.router, tags=["health"])
router.include_router(agents.router, prefix="/agents", tags=["agents"])
router.include_router(knowledge.router, prefix="/knowledge", tags=["knowledge"])
